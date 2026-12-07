import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var session: SessionStore

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Button("Log Out", role: .destructive) {
                        session.clear()
                    }
                }
            }
            .navigationTitle("Settings")
        }
    }
}
