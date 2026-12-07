import SwiftUI

struct MainTabView: View {
    var body: some View {
        TabView {
            DashboardView()
                .tabItem { Label("Dashboard", systemImage: "house") }

            VerifyView()
                .tabItem { Label("Verify", systemImage: "checkmark.shield") }

            WalletView()
                .tabItem { Label("Wallet", systemImage: "creditcard") }

            NotificationsView()
                .tabItem { Label("Alerts", systemImage: "bell") }

            SettingsView()
                .tabItem { Label("Settings", systemImage: "gearshape") }
        }
    }
}
