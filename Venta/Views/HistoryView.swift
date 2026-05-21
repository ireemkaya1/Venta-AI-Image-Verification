//
//  HistoryView.swift
//  Vanta
//

import SwiftUI

struct HistoryView: View {
    @State private var viewModel: HistoryViewModel
    @Binding var navigationPath: NavigationPath
    @State private var showError = false
    @State private var confirmClear = false

    init(viewModel: HistoryViewModel, navigationPath: Binding<NavigationPath>) {
        _viewModel = State(initialValue: viewModel)
        _navigationPath = navigationPath
    }

    var body: some View {
        NavigationStack(path: $navigationPath) {
            ZStack {
                Theme.appBackground.ignoresSafeArea()

                VStack(spacing: 0) {
                    historyHeader
                        .padding(.horizontal, 20)
                        .padding(.top, 12)
                        .padding(.bottom, 16)

                    if !viewModel.didLoadOnce && viewModel.isLoading {
                        Spacer()
                        ProgressView("Loading…")
                            .tint(Brand.primary)
                            .foregroundStyle(Brand.textSecondary)
                        Spacer()
                    } else if viewModel.records.isEmpty {
                        emptyState
                    } else {
                        recordList
                    }
                }
            }
            .preferredColorScheme(.dark)
            .navigationBarHidden(true)
            .navigationDestination(for: HistoryRecordDTO.self) { record in
                HistoryDetailView(id: record.id)
            }
            .alert("Something went wrong", isPresented: $showError, presenting: viewModel.errorMessage) { _ in
                Button("OK") { viewModel.errorMessage = nil }
            } message: { Text($0) }
            .onChange(of: viewModel.errorMessage) { _, v in showError = v != nil }
            .confirmationDialog("Clear all history?", isPresented: $confirmClear, titleVisibility: .visible) {
                Button("Delete everything", role: .destructive) {
                    Task { await viewModel.clearAll() }
                }
                Button("Cancel", role: .cancel) {}
            } message: {
                Text("This permanently removes every analysis from the backend for this device.")
            }
            .task {
                if !viewModel.didLoadOnce { await viewModel.refresh() }
            }
        }
    }

    // MARK: - Header

    private var historyHeader: some View {
        HStack(alignment: .center, spacing: 12) {
            Text("History")
                .font(.system(size: 28, weight: .bold, design: .rounded))
                .foregroundStyle(Brand.textPrimary)

            Spacer(minLength: 0)

            iconButton(
                systemName: "arrow.clockwise",
                tint: Brand.primary,
                disabled: viewModel.isLoading
            ) {
                UIImpactFeedbackGenerator(style: .light).impactOccurred()
                Task { await viewModel.refresh() }
            }

            if !viewModel.records.isEmpty {
                iconButton(systemName: "trash", tint: Brand.manipulated, disabled: false) {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    confirmClear = true
                }
            }
        }
    }

    private func iconButton(
        systemName: String,
        tint: Color,
        disabled: Bool,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            Image(systemName: systemName)
                .font(.title3.weight(.semibold))
                .foregroundStyle(tint)
                .frame(width: 36, height: 36)
        }
        .buttonStyle(.plain)
        .disabled(disabled)
        .opacity(disabled ? 0.5 : 1)
    }

    // MARK: - Empty state

    private var emptyState: some View {
        VStack(spacing: 12) {
            Spacer()
            ZStack {
                Circle()
                    .fill(Brand.bgElevated)
                    .frame(width: 84, height: 84)
                Circle()
                    .strokeBorder(Brand.primary.opacity(0.25), lineWidth: 1)
                    .frame(width: 84, height: 84)
                Image(systemName: "tray")
                    .font(.system(size: 36, weight: .light))
                    .foregroundStyle(Brand.primary)
            }
            Text("No analyses yet")
                .font(.headline)
                .foregroundStyle(Brand.textPrimary)
            Text("Your results will appear here.")
                .font(.subheadline)
                .foregroundStyle(Brand.textSecondary)
            Spacer()
        }
    }

    // MARK: - List

    private var recordList: some View {
        List {
            ForEach(viewModel.records) { record in
                ZStack {
                    HistoryRecordRow(record: record)
                        .padding(.horizontal, 14)
                        .padding(.vertical, 4)
                        .background(
                            RoundedRectangle(cornerRadius: 16, style: .continuous)
                                .fill(Brand.bgSurface)
                        )
                        .overlay(
                            RoundedRectangle(cornerRadius: 16, style: .continuous)
                                .strokeBorder(Brand.border, lineWidth: 1)
                        )
                    NavigationLink(value: record) { EmptyView() }.opacity(0)
                }
                .listRowBackground(Color.clear)
                .listRowSeparator(.hidden)
                .listRowInsets(EdgeInsets(top: 5, leading: 16, bottom: 5, trailing: 16))
                .swipeActions(edge: .trailing, allowsFullSwipe: true) {
                    Button(role: .destructive) {
                        Task { await viewModel.delete(id: record.id) }
                    } label: {
                        Label("Delete", systemImage: "trash")
                    }
                }
            }
        }
        .listStyle(.plain)
        .scrollContentBackground(.hidden)
        .refreshable { await viewModel.refresh() }
    }
}
