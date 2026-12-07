import SwiftUI

/// Root navigator — shows Login or the main tab bar based on auth state.
struct RootView: View {
    @EnvironmentObject var session: SessionStore

    var body: some View {
        if session.isAuthenticated {
            MainTabView()
        } else {
            LoginView()
        }
    }
}
