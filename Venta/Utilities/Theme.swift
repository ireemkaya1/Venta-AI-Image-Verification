//
//  Theme.swift
//  Vanta
//
//  Dark-mode brand tokens — deep ink surfaces with subtle neon accents.
//

import SwiftUI

enum Brand {
    // MARK: - Surfaces (deep ink palette)

    /// Outermost app background. Almost black, with a hint of cool navy.
    static let bgPrimary = Color(red: 0.035, green: 0.043, blue: 0.070)
    /// Standard card / sheet surface.
    static let bgSurface = Color(red: 0.070, green: 0.082, blue: 0.118)
    /// Elevated controls (chips, secondary buttons, picker tiles).
    static let bgElevated = Color(red: 0.105, green: 0.122, blue: 0.165)
    /// Hairline border / divider on dark surfaces.
    static let border = Color.white.opacity(0.07)
    /// Stronger border for focused/active cards.
    static let borderStrong = Color.white.opacity(0.14)

    // MARK: - Text

    static let textPrimary = Color.white.opacity(0.96)
    static let textSecondary = Color.white.opacity(0.66)
    static let textTertiary = Color.white.opacity(0.42)

    // MARK: - Neon accents

    /// Primary accent — vivid cyan. Used for CTAs and brand marks.
    static let primary = Color(red: 0.12, green: 0.82, blue: 0.98)
    /// Secondary accent — electric indigo.
    static let secondary = Color(red: 0.46, green: 0.46, blue: 0.99)
    /// Tertiary neon accent — magenta. Used sparingly for highlights.
    static let accentMagenta = Color(red: 0.96, green: 0.36, blue: 0.86)

    // Retained for compatibility with older references
    static let deepNavy = Color(red: 0.035, green: 0.043, blue: 0.070)
    static let midNavy = Color(red: 0.070, green: 0.082, blue: 0.118)

    // MARK: - Decision palette (dark-mode tuned)

    static let authentic = Color(red: 0.28, green: 0.92, blue: 0.62)
    static let suspicious = Color(red: 1.00, green: 0.72, blue: 0.28)
    static let manipulated = Color(red: 1.00, green: 0.40, blue: 0.52)

    // MARK: - Status palette

    static let statusCompleted = Color(red: 0.28, green: 0.92, blue: 0.62)
    static let statusFallback = Color(red: 1.00, green: 0.72, blue: 0.28)
    static let statusUnavailable = Color(red: 0.62, green: 0.66, blue: 0.74)
    static let statusError = Color(red: 1.00, green: 0.40, blue: 0.52)
}

enum Theme {
    static let cardCornerRadius: CGFloat = 22
    static let smallCornerRadius: CGFloat = 14
    static let buttonCornerRadius: CGFloat = 16

    // MARK: - Decision helpers

    static func color(for decision: ForgeryDecision) -> Color {
        switch decision {
        case .authentic:   return Brand.authentic
        case .suspicious:  return Brand.suspicious
        case .manipulated: return Brand.manipulated
        }
    }

    static func gradient(for decision: ForgeryDecision) -> LinearGradient {
        let colors: [Color]
        switch decision {
        case .authentic:
            colors = [Brand.authentic, Color(red: 0.18, green: 0.78, blue: 0.92)]
        case .suspicious:
            colors = [Brand.suspicious, Color(red: 1.00, green: 0.48, blue: 0.32)]
        case .manipulated:
            colors = [Brand.manipulated, Brand.accentMagenta]
        }
        return LinearGradient(colors: colors, startPoint: .topLeading, endPoint: .bottomTrailing)
    }

    static func systemImage(for decision: ForgeryDecision) -> String {
        switch decision {
        case .authentic:   return "checkmark.seal.fill"
        case .suspicious:  return "exclamationmark.questionmark"
        case .manipulated: return "exclamationmark.triangle.fill"
        }
    }

    static func explanation(for decision: ForgeryDecision) -> String {
        switch decision {
        case .authentic:
            return "No strong manipulation signals were detected."
        case .suspicious:
            return "Some technical signals require attention."
        case .manipulated:
            return "Multiple analysis signals indicate possible manipulation."
        }
    }

    // MARK: - Brand gradients

    static var brandGradient: LinearGradient {
        LinearGradient(
            colors: [Brand.primary, Brand.secondary],
            startPoint: .topLeading,
            endPoint: .bottomTrailing
        )
    }

    /// Subtle radial halo behind hero elements on dark surfaces.
    static var heroBackgroundGradient: LinearGradient {
        LinearGradient(
            colors: [Brand.primary.opacity(0.22), Brand.secondary.opacity(0.08), .clear],
            startPoint: .topLeading,
            endPoint: .bottomTrailing
        )
    }

    /// Full-screen ambient gradient used as the app background.
    static var appBackground: LinearGradient {
        LinearGradient(
            colors: [
                Brand.bgPrimary,
                Color(red: 0.055, green: 0.065, blue: 0.110),
                Brand.bgPrimary
            ],
            startPoint: .topLeading,
            endPoint: .bottomTrailing
        )
    }

    // MARK: - Shadows / glows

    /// Neutral drop shadow for cards on dark surfaces.
    static func surfaceShadow() -> Color {
        Color.black.opacity(0.45)
    }
}

// MARK: - Reusable view modifiers

/// Adds a soft neon glow around a view using the given accent color.
struct NeonGlow: ViewModifier {
    let color: Color
    var radius: CGFloat = 14
    var opacity: Double = 0.45

    func body(content: Content) -> some View {
        content
            .shadow(color: color.opacity(opacity), radius: radius, x: 0, y: 0)
            .shadow(color: color.opacity(opacity * 0.5), radius: radius * 2, x: 0, y: 4)
    }
}

extension View {
    func neonGlow(_ color: Color, radius: CGFloat = 14, opacity: Double = 0.45) -> some View {
        modifier(NeonGlow(color: color, radius: radius, opacity: opacity))
    }
}
