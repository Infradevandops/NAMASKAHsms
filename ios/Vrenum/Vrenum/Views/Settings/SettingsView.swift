import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var session: SessionStore
    @State private var userEmail: String = ""
    @State private var tier: String = ""
    @State private var isLoading = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 16) {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Email")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    Text(userEmail)
                        .font(.subheadline)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding()
                .background(.gray.opacity(0.1), in: RoundedRectangle(cornerRadius: 8))

                VStack(alignment: .leading, spacing: 8) {
                    Text("Subscription Tier")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    Text(tier)
                        .font(.subheadline.bold())
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding()
                .background(.blue.opacity(0.1), in: RoundedRectangle(cornerRadius: 8))

                Button(action: { Task { await logout() } }) {
                    Text("Log Out")
                        .fontWeight(.semibold)
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.red)
                        .foregroundStyle(.white)
                        .clipShape(RoundedRectangle(cornerRadius: 10))
                }

                Spacer()
            }
            .padding()
            .navigationTitle("Settings")
            .onAppear { Task { await loadSettings() } }
        }
    }

    private func loadSettings() async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/auth/me"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(UserProfile.self, from: data)
                await MainActor.run {
                    userEmail = body.email
                    tier = body.subscriptionTier ?? "Freemium"
                }
            }
        } catch {}
    }

    private func logout() async {
        session.clear()
    }
}
