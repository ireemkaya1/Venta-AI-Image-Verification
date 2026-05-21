//
//  ScoreRingView.swift
//  Vanta
//

import SwiftUI

struct ScoreRingView: View {
    let score: Double
    let decision: ForgeryDecision
    var lineWidth: CGFloat = 12
    var animate: Bool = true

    @State private var animatedTrim: CGFloat = 0

    var body: some View {
        ZStack {
            Circle()
                .stroke(Color.white.opacity(0.08), lineWidth: lineWidth)

            Circle()
                .trim(from: 0, to: animatedTrim)
                .stroke(
                    Theme.gradient(for: decision),
                    style: StrokeStyle(lineWidth: lineWidth, lineCap: .round)
                )
                .rotationEffect(.degrees(-90))
                .shadow(color: Theme.color(for: decision).opacity(0.55), radius: 10)

            VStack(spacing: 1) {
                Text(Formatters.formattedScore(score))
                    .font(.system(size: 40, weight: .bold, design: .rounded))
                    .monospacedDigit()
                    .foregroundStyle(Brand.textPrimary)
                Text("/ 100")
                    .font(.caption.weight(.medium))
                    .foregroundStyle(Brand.textSecondary)
            }
        }
        .aspectRatio(1, contentMode: .fit)
        .onAppear { updateTrim() }
        .onChange(of: score) { _, _ in updateTrim() }
    }

    private func updateTrim() {
        let target = CGFloat(max(0, min(score, 100)) / 100.0)
        if animate {
            withAnimation(.easeOut(duration: 0.8)) { animatedTrim = target }
        } else {
            animatedTrim = target
        }
    }
}
