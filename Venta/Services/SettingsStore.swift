//
//  SettingsStore.swift
//  Venta: AI Image Verification
//

import Foundation
import Observation

private enum SettingsKeys {
    static let apiBaseURL = "venta.settings.apiBaseURL"
}

@Observable
final class SettingsStore {
    static let defaultAPIBaseURL = "http://127.0.0.1:8000"

    private let defaults: UserDefaults

    var apiBaseURL: String {
        didSet {
            let trimmed = apiBaseURL.trimmingCharacters(in: .whitespacesAndNewlines)
            defaults.set(trimmed, forKey: SettingsKeys.apiBaseURL)
        }
    }

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        self.apiBaseURL = defaults.string(forKey: SettingsKeys.apiBaseURL)
            ?? Self.defaultAPIBaseURL
    }

    func resetToDefaults() {
        apiBaseURL = Self.defaultAPIBaseURL
    }
}
