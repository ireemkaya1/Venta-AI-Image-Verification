//
//  HistoryDetailViewModel.swift
//  Venta: AI Image Verification
//

import Foundation
import Observation

@Observable
final class HistoryDetailViewModel {
    private(set) var response: ImageAnalysisResponse?
    private(set) var isLoading: Bool = false
    var errorMessage: String?

    private let client: APIClient

    init(client: APIClient) {
        self.client = client
    }

    func load(id: String) async {
        isLoading = true
        defer { isLoading = false }
        do {
            response = try await client.fetchAnalysisDetail(id: id)
            errorMessage = nil
        } catch let error as APIError {
            errorMessage = error.localizedDescription
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
