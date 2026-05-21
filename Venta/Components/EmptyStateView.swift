//
//  EmptyStateView.swift
//  Vanta
//

import SwiftUI

struct EmptyStateView: View {
    let systemImage: String
    let title: String
    let message: String

    var body: some View {
        VStack(spacing: 14) {
            ZStack {
                Circle()
                    .fill(Brand.bgElevated)
                    .frame(width: 84, height: 84)
                Circle()
                    .strokeBorder(Brand.primary.opacity(0.25), lineWidth: 1)
                    .frame(width: 84, height: 84)
                Image(systemName: systemImage)
                    .font(.system(size: 36, weight: .light))
                    .foregroundStyle(Brand.primary)
            }
            Text(title)
                .font(.headline)
                .foregroundStyle(Brand.textPrimary)
            Text(message)
                .font(.subheadline)
                .foregroundStyle(Brand.textSecondary)
                .multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .padding(32)
    }
}
