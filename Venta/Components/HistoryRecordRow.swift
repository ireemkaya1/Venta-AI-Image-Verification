//
//  HistoryRecordRow.swift
//  Vanta
//

import SwiftUI

struct HistoryRecordRow: View {
    let record: HistoryRecordDTO

    var body: some View {
        HStack(spacing: 12) {
            thumbnail

            VStack(alignment: .leading, spacing: 4) {
                Text(record.originalFileName ?? "Untitled")
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(Brand.textPrimary)
                    .lineLimit(1)
                    .truncationMode(.middle)

                Text(Formatters.shortDate(record.createdAt))
                    .font(.caption)
                    .foregroundStyle(Brand.textSecondary)
            }

            Spacer(minLength: 8)

            if let decision = record.decision {
                DecisionBadgeView(decision: decision, size: .compact, style: .plain)
            }

            Image(systemName: "chevron.right")
                .font(.caption.weight(.bold))
                .foregroundStyle(Brand.textTertiary)
                .padding(.leading, 4)
        }
        .padding(.vertical, 12)
    }

    @ViewBuilder
    private var thumbnail: some View {
        let shape = RoundedRectangle(cornerRadius: 12, style: .continuous)
        Group {
            if let urlStr = record.thumbnailURL, let url = URL(string: urlStr) {
                AsyncImage(url: url) { phase in
                    switch phase {
                    case .success(let img): img.resizable().scaledToFill()
                    default: fallbackIcon
                    }
                }
            } else {
                fallbackIcon
            }
        }
        .frame(width: 56, height: 56)
        .clipShape(shape)
        .overlay(shape.strokeBorder(Brand.border, lineWidth: 1))
    }

    private var fallbackIcon: some View {
        Brand.bgElevated
            .overlay(
                Image(systemName: "photo")
                    .font(.title3)
                    .foregroundStyle(Brand.textTertiary)
            )
    }
}
