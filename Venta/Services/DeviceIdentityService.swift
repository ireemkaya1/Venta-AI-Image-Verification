//
//  DeviceIdentityService.swift
//  Venta: AI Image Verification
//
//  Provides a stable anonymous device identifier persisted across launches.
//

import Foundation
import Security

protocol DeviceIdentityService: AnyObject {
    var deviceId: String { get }
}

private enum DeviceIdentityKeys {
    static let service = "com.venta.deviceIdentity"
    static let account = "anonymousDeviceId"
    static let userDefaults = "venta.deviceId"
}

/// Persists the device ID in Keychain so it survives app reinstalls (when
/// using the same iCloud account) and falls back to UserDefaults if the
/// Keychain isn't available (e.g. simulator edge cases).
final class KeychainBackedDeviceIdentity: DeviceIdentityService {
    private let defaults: UserDefaults
    private var cached: String?

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    var deviceId: String {
        if let cached { return cached }
        if let existing = readFromKeychain() {
            cached = existing
            return existing
        }
        if let existing = defaults.string(forKey: DeviceIdentityKeys.userDefaults) {
            cached = existing
            // Try to upgrade into Keychain for future launches.
            _ = writeToKeychain(existing)
            return existing
        }
        let generated = UUID().uuidString
        if !writeToKeychain(generated) {
            defaults.set(generated, forKey: DeviceIdentityKeys.userDefaults)
        }
        cached = generated
        return generated
    }

    private func readFromKeychain() -> String? {
        var query: [String: Any] = baseQuery
        query[kSecMatchLimit as String] = kSecMatchLimitOne
        query[kSecReturnData as String] = kCFBooleanTrue as Any

        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)
        guard status == errSecSuccess,
              let data = item as? Data,
              let value = String(data: data, encoding: .utf8) else {
            return nil
        }
        return value
    }

    @discardableResult
    private func writeToKeychain(_ value: String) -> Bool {
        guard let data = value.data(using: .utf8) else { return false }
        var query = baseQuery
        query[kSecValueData as String] = data
        query[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlock

        SecItemDelete(query as CFDictionary)
        let status = SecItemAdd(query as CFDictionary, nil)
        return status == errSecSuccess
    }

    private var baseQuery: [String: Any] {
        [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: DeviceIdentityKeys.service,
            kSecAttrAccount as String: DeviceIdentityKeys.account,
        ]
    }
}

/// Lightweight fallback that stores the device ID in UserDefaults. Useful
/// for tests and previews.
final class UserDefaultsBackedDeviceIdentity: DeviceIdentityService {
    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    var deviceId: String {
        if let existing = defaults.string(forKey: DeviceIdentityKeys.userDefaults) {
            return existing
        }
        let generated = UUID().uuidString
        defaults.set(generated, forKey: DeviceIdentityKeys.userDefaults)
        return generated
    }
}
