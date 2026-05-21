//
//  ImageAnalysisResponse.swift
//  Venta: AI Image Verification
//

import Foundation

struct ImageAnalysisResponse: Codable, Hashable, Identifiable {
    let id: String
    let deviceId: String
    let metadata: ImageMetadataDTO
    let overallScore: Double
    let decision: ForgeryDecision
    let disclaimer: String
    let algorithms: [AlgorithmResultDTO]
    let thumbnailURL: String?
    let imageURL: String?
    let createdAt: Date

    enum CodingKeys: String, CodingKey {
        case id
        case deviceId = "device_id"
        case metadata
        case overallScore = "overall_score"
        case decision
        case disclaimer
        case algorithms
        case thumbnailURL = "thumbnail_url"
        case imageURL = "image_url"
        case createdAt = "created_at"
    }
}
