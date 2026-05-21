//
//  Venta__AI_Image_VerificationApp.swift
//  Venta: AI Image Verification
//

import SwiftUI

@main
struct Venta__AI_Image_VerificationApp: App {
    @State private var appEnvironment = AppEnvironment.make()

    var body: some Scene {
        WindowGroup {
            RootTabView()
                .environment(appEnvironment)
                .preferredColorScheme(.dark)
                .tint(Brand.primary)
        }
    }
}
