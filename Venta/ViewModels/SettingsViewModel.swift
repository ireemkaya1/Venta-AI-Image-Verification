//
//  SettingsViewModel.swift
//  Venta: AI Image Verification
//

import Foundation
import Observation

@Observable
final class SettingsViewModel {
    var apiBaseURL: String
    var isClearing: Bool = false
    var infoMessage: String?
    var errorMessage: String?

    private let settings: SettingsStore
    private let client: APIClient

    init(settings: SettingsStore, client: APIClient) {
        self.settings = settings
        self.client = client
        self.apiBaseURL = settings.apiBaseURL
    }

    func saveBaseURL() {
        let trimmed = apiBaseURL.trimmingCharacters(in: .whitespacesAndNewlines)
        guard URL(string: trimmed) != nil else {
            errorMessage = APIError.invalidURL.localizedDescription
            return
        }
        settings.apiBaseURL = trimmed
        infoMessage = "API base URL saved."
    }

    func resetBaseURL() {
        settings.resetToDefaults()
        apiBaseURL = settings.apiBaseURL
        infoMessage = "Restored default API base URL."
    }

    func clearHistory() async {
        isClearing = true
        defer { isClearing = false }
        do {
            let count = try await client.clearHistory()
            infoMessage = count == 0 ? "No history to delete." : "Deleted \(count) record(s)."
        } catch let error as APIError {
            errorMessage = error.localizedDescription
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
