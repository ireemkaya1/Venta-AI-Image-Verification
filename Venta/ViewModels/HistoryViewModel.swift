//
//  HistoryViewModel.swift
//  Venta: AI Image Verification
//

import Foundation
import Observation

@Observable
final class HistoryViewModel {
    private(set) var records: [HistoryRecordDTO] = []
    private(set) var isLoading: Bool = false
    var errorMessage: String?
    private(set) var didLoadOnce: Bool = false

    private let client: APIClient

    init(client: APIClient) {
        self.client = client
    }

    func refresh() async {
        isLoading = true
        defer {
            isLoading = false
            didLoadOnce = true
        }
        do {
            records = try await client.fetchHistory()
            errorMessage = nil
        } catch let error as APIError {
            errorMessage = error.localizedDescription
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func delete(id: String) async {
        do {
            try await client.deleteAnalysis(id: id)
            records.removeAll { $0.id == id }
        } catch let error as APIError {
            errorMessage = error.localizedDescription
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func clearAll() async {
        do {
            _ = try await client.clearHistory()
            records.removeAll()
        } catch let error as APIError {
            errorMessage = error.localizedDescription
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
