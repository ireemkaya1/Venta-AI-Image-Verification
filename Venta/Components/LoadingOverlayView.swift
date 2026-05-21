//
//  LoadingOverlayView.swift
//  Vanta
//

import SwiftUI

struct LoadingOverlayView: View {
    let title: String
    var subtitle: String? = nil

    var body: some View {
        ZStack {
            Color.black.opacity(0.55).ignoresSafeArea()

            VStack(spacing: 16) {
                ProgressView()
                    .controlSize(.large)
                    .tint(Brand.primary)

                Text(title)
                    .font(.headline)
                    .foregroundStyle(Brand.textPrimary)

                if let subtitle {
                    Text(subtitle)
                        .font(.footnote)
                        .foregroundStyle(Brand.textSecondary)
                        .multilineTextAlignment(.center)
                }
            }
            .padding(28)
            .background(
                RoundedRectangle(cornerRadius: 22, style: .continuous)
                    .fill(Brand.bgSurface)
            )
            .overlay(
                RoundedRectangle(cornerRadius: 22, style: .continuous)
                    .strokeBorder(Brand.primary.opacity(0.35), lineWidth: 1)
            )
            .neonGlow(Brand.primary, radius: 18, opacity: 0.40)
        }
        .transition(.opacity)
    }
}
