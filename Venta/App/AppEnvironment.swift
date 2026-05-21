//
//  AppEnvironment.swift
//  Venta: AI Image Verification
//
//  Application-wide singletons (API client, settings store, device identity)
//  injected via SwiftUI's `Environment` so view models can be constructed
//  cheaply and tests can swap implementations.
//

import Foundation
import Observation

enum AppTab: Hashable {
    case analyze
    case history
}

@Observable
final class AppEnvironment {
    let deviceIdentity: any DeviceIdentityService
    let settings: SettingsStore
    let apiClient: APIClient

    /// Currently selected root tab. Mutated from anywhere to drive
    /// programmatic tab switching (e.g. from the Result screen).
    var selectedTab: AppTab = .analyze

    init(
        deviceIdentity: any DeviceIdentityService,
        settings: SettingsStore,
        apiClient: APIClient
    ) {
        self.deviceIdentity = deviceIdentity
        self.settings = settings
        self.apiClient = apiClient
    }

    static func make() -> AppEnvironment {
        let identity = KeychainBackedDeviceIdentity()
        let settings = SettingsStore()
        let client = APIClient(settings: settings, identity: identity)
        return AppEnvironment(
            deviceIdentity: identity,
            settings: settings,
            apiClient: client
        )
    }
}
