//
//  Formatters.swift
//  Venta: AI Image Verification
//

import Foundation

enum Formatters {
    static let fileSize: ByteCountFormatter = {
        let f = ByteCountFormatter()
        f.allowedUnits = [.useKB, .useMB]
        f.countStyle = .file
        return f
    }()

    static let date: DateFormatter = {
        let f = DateFormatter()
        f.dateStyle = .medium
        f.timeStyle = .short
        return f
    }()

    static func formattedFileSize(_ bytes: Int64) -> String {
        fileSize.string(fromByteCount: bytes)
    }

    static func formattedDate(_ date: Date) -> String {
        date.formatted(date: .abbreviated, time: .shortened)
    }

    static func shortDate(_ date: Date) -> String {
        let calendar = Calendar.current
        if calendar.isDateInToday(date) {
            return "Today, \(date.formatted(date: .omitted, time: .shortened))"
        }
        if calendar.isDateInYesterday(date) {
            return "Yesterday"
        }
        return date.formatted(date: .abbreviated, time: .omitted)
    }

    static func formattedScore(_ score: Double?) -> String {
        guard let score else { return "—" }
        return String(format: "%.1f", score)
    }
}
