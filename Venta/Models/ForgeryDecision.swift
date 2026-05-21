//
//  ForgeryDecision.swift
//  Venta: AI Image Verification
//

import Foundation
import SwiftUI

enum ForgeryDecision: String, Codable, CaseIterable, Hashable {
    case authentic = "Looks Authentic"
    case suspicious = "Suspicious"
    case manipulated = "Likely Manipulated"

    init(score: Double) {
        switch score {
        case ..<40:  self = .authentic
        case 40..<75: self = .suspicious
        default:      self = .manipulated
        }
    }
}
