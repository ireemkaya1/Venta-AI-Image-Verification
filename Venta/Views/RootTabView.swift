//
//  RootTabView.swift
//  Vanta
//

import SwiftUI

struct RootTabView: View {
    @Environment(AppEnvironment.self) private var env
    @State private var analyzePath = NavigationPath()
    @State private var historyPath = NavigationPath()

    var body: some View {
        @Bindable var env = env
        TabView(selection: $env.selectedTab) {
            AnalyzeView(
                viewModel: AnalyzeViewModel(client: env.apiClient),
                navigationPath: $analyzePath
            )
            .tabItem { Label("Analyze", systemImage: "wand.and.stars") }
            .tag(AppTab.analyze)

            HistoryView(
                viewModel: HistoryViewModel(client: env.apiClient),
                navigationPath: $historyPath
            )
            .tabItem { Label("History", systemImage: "clock.arrow.circlepath") }
            .tag(AppTab.history)
        }
        .tint(Brand.primary)
        .preferredColorScheme(.dark)
        .onAppear(perform: configureTabBarAppearance)
        .onChange(of: env.selectedTab) { _, tab in
            switch tab {
            case .analyze:
                analyzePath = NavigationPath()
            case .history:
                historyPath = NavigationPath()
            }
        }
    }

    private func configureTabBarAppearance() {
        let appearance = UITabBarAppearance()
        appearance.configureWithOpaqueBackground()
        appearance.backgroundColor = UIColor(red: 0.045, green: 0.055, blue: 0.090, alpha: 1.0)
        appearance.shadowColor = UIColor.white.withAlphaComponent(0.06)

        // Selected: vivid cyan; unselected: muted.
        let selected = UIColor(red: 0.12, green: 0.82, blue: 0.98, alpha: 1.0)
        let unselected = UIColor.white.withAlphaComponent(0.45)
        for item in [appearance.stackedLayoutAppearance,
                     appearance.inlineLayoutAppearance,
                     appearance.compactInlineLayoutAppearance] {
            item.selected.iconColor = selected
            item.selected.titleTextAttributes = [.foregroundColor: selected]
            item.normal.iconColor = unselected
            item.normal.titleTextAttributes = [.foregroundColor: unselected]
        }
        UITabBar.appearance().standardAppearance = appearance
        UITabBar.appearance().scrollEdgeAppearance = appearance
    }
}

#Preview {
    RootTabView()
        .environment(AppEnvironment.make())
}
