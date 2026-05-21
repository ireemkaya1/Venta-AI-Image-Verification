//
//  ImageMetadataDTO.swift
//  Venta: AI Image Verification
//

import Foundation

struct ImageMetadataDTO: Codable, Hashable {
    let fileName: String
    let fileType: String
    let fileSize: Int64
    let width: Int
    let height: Int

    enum CodingKeys: String, CodingKey {
        case fileName = "file_name"
        case fileType = "file_type"
        case fileSize = "file_size"
        case width
        case height
    }
}
