//
//  HistoryDetailView.swift
//  Venta: AI Image Verification
//

import SwiftUI

struct HistoryDetailView: View {
    let id: String

    @Environment(AppEnvironment.self) private var env
    @State private var viewModel: HistoryDetailViewModel?
    @State private var showError: Bool = false

    var body: some View {
        ZStack {
            Theme.appBackground.ignoresSafeArea()
            Group {
                if let response = viewModel?.response {
                    ResultView(response: response, onDone: nil, hidesActionButtons: true)
                } else if viewModel?.isLoading == true {
                    ProgressView("Loading…")
                        .tint(Brand.primary)
                        .foregroundStyle(Brand.textSecondary)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    EmptyStateView(
                        systemImage: "exclamationmark.triangle",
                        title: "Couldn't load result",
                        message: viewModel?.errorMessage ?? "Please try again."
                    )
                }
            }
        }
        .preferredColorScheme(.dark)
        .navigationBarHidden(true)
        .navigationBarBackButtonHidden(true)
        .task {
            if viewModel == nil {
                viewModel = HistoryDetailViewModel(client: env.apiClient)
            }
            await viewModel?.load(id: id)
        }
        .alert("Something went wrong", isPresented: $showError, presenting: viewModel?.errorMessage) { _ in
            Button("OK") { viewModel?.errorMessage = nil }
        } message: { message in
            Text(message)
        }
        .onChange(of: viewModel?.errorMessage) { _, newValue in
            showError = (newValue != nil)
        }
    }
}
