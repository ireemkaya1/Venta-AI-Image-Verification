//
//  APIClient.swift
//  Venta: AI Image Verification
//
//  Thin wrapper around URLSession that speaks to the Vanta FastAPI backend.
//
//  The class is MainActor-isolated (matching the project default). All public
//  methods are `async`, so the main thread is never blocked between
//  `URLSession` suspension points.
//

import Foundation

final class APIClient {
    private let session: URLSession
    /// Longer timeouts for upload + analysis (large photos can take 30–90s).
    private let uploadSession: URLSession
    private let settings: SettingsStore
    private let identity: any DeviceIdentityService

    private static func makeUploadSession() -> URLSession {
        let config = URLSessionConfiguration.default
        config.timeoutIntervalForRequest = 120
        config.timeoutIntervalForResource = 300
        config.waitsForConnectivity = true
        return URLSession(configuration: config)
    }

    private let decoder: JSONDecoder = {
        let d = JSONDecoder()
        let iso = ISO8601DateFormatter()
        iso.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        let isoNoFraction = ISO8601DateFormatter()
        isoNoFraction.formatOptions = [.withInternetDateTime]

        d.dateDecodingStrategy = .custom { decoder in
            let container = try decoder.singleValueContainer()
            let string = try container.decode(String.self)
            if let date = iso.date(from: string) { return date }
            if let date = isoNoFraction.date(from: string) { return date }
            // Some servers return space-separated timestamps.
            let normalised = string.replacingOccurrences(of: " ", with: "T")
            if let date = iso.date(from: normalised) { return date }
            if let date = isoNoFraction.date(from: normalised) { return date }
            throw DecodingError.dataCorruptedError(
                in: container,
                debugDescription: "Unrecognised date: \(string)"
            )
        }
        return d
    }()

    init(
        session: URLSession = .shared,
        uploadSession: URLSession? = nil,
        settings: SettingsStore,
        identity: any DeviceIdentityService
    ) {
        self.session = session
        self.uploadSession = uploadSession ?? Self.makeUploadSession()
        self.settings = settings
        self.identity = identity
    }

    // MARK: - Public API

    func uploadImage(
        fileData: Data,
        fileName: String,
        mimeType: String
    ) async throws -> ImageAnalysisResponse {
        guard !fileData.isEmpty else {
            throw APIError.noImageSelected
        }
        let url = try makeURL(path: "/api/v1/analysis/upload")
        let boundary = "Boundary-\(UUID().uuidString)"
        let body = makeMultipartBody(
            boundary: boundary,
            fields: ["device_id": identity.deviceId],
            file: (name: "file", fileName: fileName, mimeType: mimeType, data: fileData)
        )

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue(
            "multipart/form-data; boundary=\(boundary)",
            forHTTPHeaderField: "Content-Type"
        )
        return try await perform(request: request, body: body, session: uploadSession)
    }

    func fetchHistory() async throws -> [HistoryRecordDTO] {
        var components = try makeURLComponents(path: "/api/v1/analysis/history")
        components.queryItems = [URLQueryItem(name: "device_id", value: identity.deviceId)]
        guard let url = components.url else { throw APIError.invalidURL }
        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        return try await perform(request: request, body: nil)
    }

    func fetchAnalysisDetail(id: String) async throws -> ImageAnalysisResponse {
        let url = try makeURL(path: "/api/v1/analysis/\(id)")
        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        return try await perform(request: request, body: nil)
    }

    func deleteAnalysis(id: String) async throws {
        let url = try makeURL(path: "/api/v1/analysis/\(id)")
        var request = URLRequest(url: url)
        request.httpMethod = "DELETE"
        let _: DeleteResponseDTO = try await perform(request: request, body: nil)
    }

    func clearHistory() async throws -> Int {
        var components = try makeURLComponents(path: "/api/v1/analysis/history")
        components.queryItems = [URLQueryItem(name: "device_id", value: identity.deviceId)]
        guard let url = components.url else { throw APIError.invalidURL }
        var request = URLRequest(url: url)
        request.httpMethod = "DELETE"
        let response: DeleteResponseDTO = try await perform(request: request, body: nil)
        return response.deleted
    }

    // MARK: - Helpers

    private struct DeleteResponseDTO: Codable {
        let deleted: Int
        let disclaimer: String
    }

    private func perform<T: Decodable>(
        request: URLRequest,
        body: Data?,
        session: URLSession? = nil
    ) async throws -> T {
        let activeSession = session ?? self.session
        do {
            let data: Data
            let response: URLResponse
            if let body {
                (data, response) = try await activeSession.upload(for: request, from: body)
            } else {
                (data, response) = try await activeSession.data(for: request)
            }
            try validate(response: response, data: data)
            do {
                return try decoder.decode(T.self, from: data)
            } catch {
                throw APIError.decoding(error.localizedDescription)
            }
        } catch let error as APIError {
            throw error
        } catch let urlError as URLError {
            throw APIError.network(urlError.localizedDescription)
        } catch {
            throw APIError.network(error.localizedDescription)
        }
    }

    private func validate(response: URLResponse, data: Data) throws {
        guard let http = response as? HTTPURLResponse else {
            throw APIError.unknown
        }
        guard (200..<300).contains(http.statusCode) else {
            let message = extractErrorMessage(from: data) ?? "Request failed."
            switch http.statusCode {
            case 413: throw APIError.fileTooLarge
            case 415: throw APIError.unsupportedFormat
            default:  throw APIError.server(statusCode: http.statusCode, message: message)
            }
        }
    }

    private func extractErrorMessage(from data: Data) -> String? {
        guard !data.isEmpty else { return nil }
        if let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
            if let str = object["detail"] as? String { return str }
            if let array = object["detail"] as? [[String: Any]] {
                let messages = array.compactMap { $0["msg"] as? String }
                if !messages.isEmpty { return messages.joined(separator: " ") }
            }
        }
        return String(data: data, encoding: .utf8)
    }

    private func makeURL(path: String) throws -> URL {
        guard let url = try makeURLComponents(path: path).url else {
            throw APIError.invalidURL
        }
        return url
    }

    private func makeURLComponents(path: String) throws -> URLComponents {
        let trimmed = settings.apiBaseURL.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty, let base = URL(string: trimmed) else {
            throw APIError.invalidURL
        }
        let full = base.appendingPathComponent(path.hasPrefix("/") ? String(path.dropFirst()) : path)
        guard let components = URLComponents(url: full, resolvingAgainstBaseURL: false) else {
            throw APIError.invalidURL
        }
        return components
    }

    private func makeMultipartBody(
        boundary: String,
        fields: [String: String],
        file: (name: String, fileName: String, mimeType: String, data: Data)
    ) -> Data {
        var body = Data()
        let crlf = "\r\n"
        let boundaryPrefix = "--\(boundary)\(crlf)"

        for (key, value) in fields {
            body.appendString(boundaryPrefix)
            body.appendString("Content-Disposition: form-data; name=\"\(key)\"\(crlf)\(crlf)")
            body.appendString("\(value)\(crlf)")
        }

        body.appendString(boundaryPrefix)
        body.appendString(
            "Content-Disposition: form-data; name=\"\(file.name)\"; filename=\"\(file.fileName)\"\(crlf)"
        )
        body.appendString("Content-Type: \(file.mimeType)\(crlf)\(crlf)")
        body.append(file.data)
        body.appendString(crlf)
        body.appendString("--\(boundary)--\(crlf)")
        return body
    }
}

private extension Data {
    mutating func appendString(_ string: String) {
        if let data = string.data(using: .utf8) {
            append(data)
        }
    }
}
