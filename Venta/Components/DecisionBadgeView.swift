//
//  DecisionBadgeView.swift
//  Vanta
//

import SwiftUI

struct DecisionBadgeView: View {
    let decision: ForgeryDecision
    var size: Size = .regular
    var style: Style = .capsule

    enum Size { case regular, compact }
    enum Style { case capsule, plain }

    var body: some View {
        HStack(spacing: 5) {
            Image(systemName: Theme.systemImage(for: decision))
            Text(decision.rawValue)
                .fontWeight(.semibold)
                .lineLimit(1)
                .minimumScaleFactor(0.85)
        }
        .font(size == .compact ? .caption : .subheadline)
        .foregroundStyle(Theme.color(for: decision))
        .modifier(BadgeStyleModifier(style: style, decision: decision, size: size))
    }
}

private struct BadgeStyleModifier: ViewModifier {
    let style: DecisionBadgeView.Style
    let decision: ForgeryDecision
    let size: DecisionBadgeView.Size

    func body(content: Content) -> some View {
        switch style {
        case .capsule:
            content
                .padding(.horizontal, size == .compact ? 9 : 13)
                .padding(.vertical, size == .compact ? 4 : 7)
                .background(Capsule().fill(Theme.color(for: decision).opacity(0.18)))
                .overlay(Capsule().strokeBorder(Theme.color(for: decision).opacity(0.55), lineWidth: 0.8))
                .shadow(color: Theme.color(for: decision).opacity(0.30), radius: 8, y: 2)
        case .plain:
            content
        }
    }
}
