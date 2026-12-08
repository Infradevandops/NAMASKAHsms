import SwiftUI

/// Root navigator — shows Splash, Login, or the main tab bar.
struct RootView: View {
    @EnvironmentObject var session: SessionStore

    var body: some View {
        Group {
            if session.isLoading {
                SplashView()
            } else if session.isAuthenticated {
                MainTabView()
                    .onReceive(NotificationCenter.default.publisher(for: .sessionExpired)) { _ in
                        session.clear()
                    }
            } else {
                LoginView()
            }
        }
    }
}
