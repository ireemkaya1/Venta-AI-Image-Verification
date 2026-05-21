//
//  APIError.swift
//  Venta: AI Image Verification
//

import Foundation

enum APIError: LocalizedError, Equatable {
    case invalidURL
    case network(String)
    case server(statusCode: Int, message: String)
    case decoding(String)
    case fileTooLarge
    case unsupportedFormat
    case noImageSelected
    case unknown

    var errorDescription: String? {
        switch self {
        case .invalidURL:
            return "The API base URL is invalid. Please update it in Settings."
        case .network(let message):
            return "Network error: \(message)"
        case .server(let statusCode, let message):
            return "Server returned \(statusCode): \(message)"
        case .decoding(let message):
            return "Failed to parse server response. \(message)"
        case .fileTooLarge:
            return "The selected image is larger than the 10 MB upload limit."
        case .unsupportedFormat:
            return "The selected file type is not supported."
        case .noImageSelected:
            return "Please pick an image first."
        case .unknown:
            return "Something went wrong. Please try again."
        }
    }
}
