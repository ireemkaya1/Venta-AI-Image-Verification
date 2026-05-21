//
//  ResultView.swift
//  Vanta
//

import SwiftUI

struct ResultView: View {
    let response: ImageAnalysisResponse
    var onDone: (() -> Void)? = nil
    var hidesActionButtons: Bool = false

    @Environment(AppEnvironment.self) private var env
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        ZStack {
            Theme.appBackground.ignoresSafeArea()

            ScrollView {
                VStack(spacing: 16) {
                    summaryCard
                    imageCard
                    metadataSection
                    algorithmsSection
                    if !hidesActionButtons {
                        actionButton
                    }
                }
                .padding(16)
                .padding(.top, 56)   // leave room for back button
            }

            backButton
        }
        .preferredColorScheme(.dark)
        .navigationBarHidden(true)
        .navigationBarBackButtonHidden(true)
    }

    // MARK: - Back button

    private var backButton: some View {
        VStack {
            HStack {
                Button {
                    UIImpactFeedbackGenerator(style: .light).impactOccurred()
                    if onDone != nil {
                        onDone?()
                    } else {
                        dismiss()
                    }
                } label: {
                    HStack(spacing: 4) {
                        Image(systemName: "chevron.left")
                            .font(.body.weight(.semibold))
                        Text("Back")
                            .font(.subheadline.weight(.semibold))
                    }
                    .foregroundStyle(Brand.primary)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 8)
                    .background(
                        Capsule().fill(Brand.bgSurface.opacity(0.9))
                    )
                    .overlay(
                        Capsule().strokeBorder(Brand.border, lineWidth: 1)
                    )
                }
                .buttonStyle(.plain)
                Spacer()
            }
            .padding(.horizontal, 16)
            .padding(.top, 8)
            Spacer()
        }
    }

    // MARK: - Summary card

    private var summaryCard: some View {
        VStack(spacing: 14) {
            ScoreRingView(score: response.overallScore, decision: response.decision)
                .frame(width: 160, height: 160)

            DecisionBadgeView(decision: response.decision)

            Text(Theme.explanation(for: response.decision))
                .font(.subheadline)
                .foregroundStyle(Brand.textSecondary)
                .multilineTextAlignment(.center)
        }
        .padding(22)
        .frame(maxWidth: .infinity)
        .background(cardBackground)
        .overlay(
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .strokeBorder(Theme.color(for: response.decision).opacity(0.40), lineWidth: 1)
        )
        .shadow(color: Theme.color(for: response.decision).opacity(0.20), radius: 24, y: 6)
    }

    // MARK: - Image preview

    @ViewBuilder
    private var imageCard: some View {
        if let urlStr = response.imageURL, let url = URL(string: urlStr) {
            AsyncImage(url: url) { phase in
                switch phase {
                case .success(let img):
                    img.resizable().scaledToFit()
                default:
                    Brand.bgElevated
                        .frame(height: 120)
                        .overlay(
                            ProgressView().tint(Brand.primary)
                        )
                }
            }
            .frame(maxWidth: .infinity, maxHeight: 220)
            .background(Brand.bgSurface)
            .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: 18, style: .continuous)
                    .strokeBorder(Brand.border, lineWidth: 1)
            )
        }
    }

    // MARK: - Metadata

    private var metadataSection: some View {
        VStack(spacing: 0) {
            metaRow(icon: "doc.fill",         label: "Filename",   value: response.metadata.fileName)
            divider
            metaRow(icon: "photo.fill",       label: "Type",       value: response.metadata.fileType.uppercased())
            divider
            metaRow(icon: "internaldrive",    label: "Size",       value: Formatters.formattedFileSize(response.metadata.fileSize))
            divider
            metaRow(icon: "aspectratio",      label: "Dimensions", value: "\(response.metadata.width) × \(response.metadata.height) px")
            divider
            metaRow(icon: "calendar",         label: "Analyzed",   value: Formatters.formattedDate(response.createdAt))
        }
        .padding(.horizontal, 14)
        .background(cardBackground)
        .overlay(
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .strokeBorder(Brand.border, lineWidth: 1)
        )
    }

    private var divider: some View {
        Rectangle().fill(Color.white.opacity(0.05)).frame(height: 1)
    }

    private func metaRow(icon: String, label: String, value: String) -> some View {
        HStack(spacing: 10) {
            Image(systemName: icon)
                .font(.footnote.weight(.medium))
                .foregroundStyle(Brand.primary)
                .frame(width: 22)
            Text(label)
                .font(.callout)
                .foregroundStyle(Brand.textSecondary)
            Spacer()
            Text(value)
                .font(.callout.weight(.medium))
                .foregroundStyle(Brand.textPrimary)
                .lineLimit(1)
                .truncationMode(.middle)
        }
        .padding(.vertical, 11)
    }

    // MARK: - Algorithms

    private var algorithmsSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Algorithm Results")
                .font(.subheadline.weight(.semibold))
                .foregroundStyle(Brand.textSecondary)
                .padding(.horizontal, 4)

            VStack(spacing: 10) {
                ForEach(response.algorithms) { result in
                    AlgorithmResultCard(result: result)
                }
            }
        }
    }

    // MARK: - Action

    private var actionButton: some View {
        Button {
            UIImpactFeedbackGenerator(style: .medium).impactOccurred()
            onDone?()
        } label: {
            HStack(spacing: 8) {
                Image(systemName: "wand.and.stars")
                Text("Analyze Another Image")
            }
            .font(.headline)
            .frame(maxWidth: .infinity)
            .frame(height: 54)
            .foregroundStyle(.black)
            .background(
                RoundedRectangle(cornerRadius: 16, style: .continuous)
                    .fill(Theme.brandGradient)
            )
            .overlay(
                RoundedRectangle(cornerRadius: 16, style: .continuous)
                    .strokeBorder(Brand.primary.opacity(0.55), lineWidth: 0.8)
            )
            .shadow(color: Brand.primary.opacity(0.45), radius: 18, y: 6)
        }
        .buttonStyle(.plain)
        .padding(.top, 4)
    }

    // MARK: - Helpers

    private var cardBackground: some ShapeStyle {
        AnyShapeStyle(Brand.bgSurface)
    }
}
