//
//  AlgorithmResultCard.swift
//  Vanta
//

import SwiftUI

struct AlgorithmResultCard: View {
    let result: AlgorithmResultDTO
    @State private var expanded = false

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 10) {
                Image(systemName: algorithmIcon)
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(Brand.primary)
                    .frame(width: 28, height: 28)
                    .background(Circle().fill(Brand.bgElevated))
                    .overlay(Circle().strokeBorder(Brand.primary.opacity(0.30), lineWidth: 0.8))

                Text(result.name)
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(Brand.textPrimary)

                Spacer()

                statusBadge
            }

            if let score = result.score {
                VStack(alignment: .leading, spacing: 5) {
                    GeometryReader { geo in
                        ZStack(alignment: .leading) {
                            Capsule().fill(Color.white.opacity(0.08))
                            Capsule()
                                .fill(scoreColor(score))
                                .frame(width: geo.size.width * CGFloat(min(max(score, 0), 100) / 100))
                                .shadow(color: scoreColor(score).opacity(0.45), radius: 6)
                        }
                    }
                    .frame(height: 7)

                    Text("\(Formatters.formattedScore(score)) / 100")
                        .font(.caption.monospacedDigit())
                        .foregroundStyle(Brand.textSecondary)
                }
            }

            if let details = result.details, !details.isEmpty {
                Button {
                    withAnimation(.easeInOut(duration: 0.18)) { expanded.toggle() }
                } label: {
                    HStack(spacing: 4) {
                        Text(expanded ? "Hide details" : "Details")
                            .font(.caption.weight(.semibold))
                        Image(systemName: expanded ? "chevron.up" : "chevron.down")
                            .font(.caption2.weight(.bold))
                    }
                    .foregroundStyle(Brand.primary)
                }
                .buttonStyle(.plain)

                if expanded {
                    Text(details)
                        .font(.caption)
                        .foregroundStyle(Brand.textSecondary)
                        .fixedSize(horizontal: false, vertical: true)
                        .transition(.opacity.combined(with: .move(edge: .top)))
                }
            }
        }
        .padding(14)
        .background(
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(Brand.bgSurface)
        )
        .overlay(
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .strokeBorder(Brand.border, lineWidth: 1)
        )
    }

    private var algorithmIcon: String {
        switch result.name.uppercased() {
        case "ORB":   return "circle.grid.3x3.fill"
        case "AKAZE": return "scope"
        case "SIFT":  return "viewfinder"
        case "SURF":  return "waveform.path.ecg"
        case "CNN":   return "brain.head.profile"
        case "LSTM":  return "waveform"
        default:      return "sparkles"
        }
    }

    private func scoreColor(_ score: Double) -> Color {
        Theme.color(for: ForgeryDecision(score: score))
    }

    private var statusBadge: some View {
        let (label, color): (String, Color) = switch result.status {
        case .completed:   ("Completed",  Brand.statusCompleted)
        case .fallback:    ("Fallback",   Brand.statusFallback)
        case .unavailable: ("Unavailable",Brand.statusUnavailable)
        case .error:       ("Error",      Brand.statusError)
        }
        return Text(label)
            .font(.caption2.weight(.bold))
            .foregroundStyle(color)
            .padding(.horizontal, 8)
            .padding(.vertical, 4)
            .background(Capsule().fill(color.opacity(0.16)))
            .overlay(Capsule().strokeBorder(color.opacity(0.45), lineWidth: 0.6))
    }
}
