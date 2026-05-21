//
//  HistoryRecordDTO.swift
//  Venta: AI Image Verification
//

import Foundation

struct HistoryRecordDTO: Codable, Hashable, Identifiable {
    let id: String
    let createdAt: Date
    let thumbnailURL: String?
    let originalFileName: String?
    let fileType: String?
    let width: Int?
    let height: Int?
    let overallScore: Double?
    let decision: ForgeryDecision?

    enum CodingKeys: String, CodingKey {
        case id
        case createdAt = "created_at"
        case thumbnailURL = "thumbnail_url"
        case originalFileName = "original_file_name"
        case fileType = "file_type"
        case width
        case height
        case overallScore = "overall_score"
        case decision
    }
}
