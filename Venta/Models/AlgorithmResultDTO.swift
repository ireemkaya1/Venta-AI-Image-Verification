//
//  AlgorithmResultDTO.swift
//  Venta: AI Image Verification
//

import Foundation

enum AlgorithmStatus: String, Codable, Hashable {
    case completed
    case unavailable
    case fallback
    case error
}

struct AlgorithmResultDTO: Codable, Hashable, Identifiable {
    let name: String
    let status: AlgorithmStatus
    let score: Double?
    let details: String?

    var id: String { name }
}
