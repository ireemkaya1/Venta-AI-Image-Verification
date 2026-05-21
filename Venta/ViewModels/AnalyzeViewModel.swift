//
//  AnalyzeViewModel.swift
//  Venta: AI Image Verification
//

import Foundation
import Observation
import PhotosUI
import SwiftUI
import UniformTypeIdentifiers

@Observable
final class AnalyzeViewModel {
    var pickerItem: PhotosPickerItem?
    private(set) var imageData: Data?
    private(set) var previewImage: UIImage?
    private(set) var fileName: String = ""
    private(set) var mimeType: String = "image/jpeg"

    private(set) var isLoading: Bool = false
    var errorMessage: String?
    private(set) var lastResult: ImageAnalysisResponse?

    private let client: APIClient

    init(client: APIClient) {
        self.client = client
    }

    func handlePickerSelection(_ item: PhotosPickerItem?) async {
        pickerItem = item
        guard let item else {
            reset()
            return
        }
        errorMessage = nil
        do {
            guard let data = try await item.loadTransferable(type: Data.self) else {
                errorMessage = APIError.noImageSelected.localizedDescription
                return
            }
            let prepared = Self.prepareForUpload(data)
            imageData = prepared.data
            previewImage = prepared.preview

            let (resolvedName, resolvedMime) = resolveNameAndMime(from: item, fallbackData: prepared.data)
            fileName = resolvedName
            mimeType = "image/jpeg"
        } catch {
            errorMessage = "Could not load the selected image."
        }
    }

    func analyze() async {
        guard let imageData, !imageData.isEmpty else {
            errorMessage = APIError.noImageSelected.localizedDescription
            return
        }
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            let response = try await client.uploadImage(
                fileData: imageData,
                fileName: fileName.isEmpty ? "upload.jpg" : fileName,
                mimeType: mimeType
            )
            lastResult = response
        } catch let error as APIError {
            errorMessage = error.localizedDescription
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func reset() {
        pickerItem = nil
        imageData = nil
        previewImage = nil
        fileName = ""
        mimeType = "image/jpeg"
        errorMessage = nil
    }

    func consumeResult() -> ImageAnalysisResponse? {
        let value = lastResult
        lastResult = nil
        return value
    }

    private func resolveNameAndMime(
        from item: PhotosPickerItem,
        fallbackData: Data
    ) -> (String, String) {
        var name = "upload"
        var ext = "jpg"
        var mime = "image/jpeg"

        if let type = item.supportedContentTypes.first {
            if let preferredExt = type.preferredFilenameExtension { ext = preferredExt }
            if let preferredMime = type.preferredMIMEType { mime = preferredMime }
        } else if let detected = detectMimeAndExt(from: fallbackData) {
            ext = detected.ext
            mime = detected.mime
        }

        if let suggested = item.itemIdentifier, !suggested.isEmpty {
            name = (suggested as NSString).lastPathComponent
        }
        if !name.contains(".") {
            name = "\(name).\(ext)"
        }
        return (name, mime)
    }

    /// Downscale large camera photos before upload so analysis finishes in time.
    private static func prepareForUpload(_ data: Data) -> (data: Data, preview: UIImage?) {
        guard let image = UIImage(data: data) else {
            return (data, UIImage(data: data))
        }
        let maxSide: CGFloat = 1600
        let w = image.size.width
        let h = image.size.height
        let longest = max(w, h)
        guard longest > maxSide else {
            if let jpeg = image.jpegData(compressionQuality: 0.85) {
                return (jpeg, image)
            }
            return (data, image)
        }
        let scale = maxSide / longest
        let newSize = CGSize(width: w * scale, height: h * scale)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        let renderer = UIGraphicsImageRenderer(size: newSize, format: format)
        let resized = renderer.image { _ in
            image.draw(in: CGRect(origin: .zero, size: newSize))
        }
        let jpeg = resized.jpegData(compressionQuality: 0.85) ?? data
        return (jpeg, resized)
    }

    private func detectMimeAndExt(from data: Data) -> (mime: String, ext: String)? {
        guard let first = data.first else { return nil }
        switch first {
        case 0x89: return ("image/png", "png")
        case 0xFF: return ("image/jpeg", "jpg")
        case 0x47: return ("image/gif", "gif")
        case 0x52: return ("image/webp", "webp")
        default:   return nil
        }
    }
}
