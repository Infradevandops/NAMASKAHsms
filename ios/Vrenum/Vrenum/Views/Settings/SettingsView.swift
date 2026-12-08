import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var user: UserProfile?
    @State private var currentTier: String?
    @State private var isLoading = false
    @State private var showLogoutAlert = false

    struct UserProfile: Decodable {
        let id: String
        let email: String
        let tier: String
        let createdAt: String

        enum CodingKeys: String, CodingKey {
            case id
            case email
            case tier
            case createdAt = "created_at"
        }
    }

    var body: some View {
        NavigationView {
            VStack(spacing: 16) {
                // Profile Section
                if let user = user {
                    VStack(alignment: .leading, spacing: 12) {
                        Text("Profile")
                            .font(.headline)

                        VStack(alignment: .leading, spacing: 8) {
                            HStack {
                                Text("Email")
                                    .font(.caption)
                                    .foregroundColor(.gray)
                                Spacer()
                                Text(user.email)
                                    .font(.caption)
                                    .monospaced()
                            }

                            Divider()

                            HStack {
                                Text("Member Since")
                                    .font(.caption)
                                    .foregroundColor(.gray)
                                Spacer()
                                Text(user.createdAt)
                                    .font(.caption)
                            }
                        }
                        .padding()
                        .background(Color.gray.opacity(0.05))
                        .cornerRadius(8)
                    }
                }

                // Tier Section
                if let tier = currentTier {
                    VStack(alignment: .leading, spacing: 12) {
                        Text("Current Plan")
                            .font(.headline)

                        HStack {
                            Text(tier.capitalized)
                                .font(.subheadline)
                            Spacer()
                            Text(tierBadge(tier))
                                .font(.caption)
                                .padding(6)
                                .background(tierColor(tier))
                                .foregroundColor(.white)
                                .cornerRadius(4)
                        }
                        .padding()
                        .background(Color.gray.opacity(0.05))
                        .cornerRadius(8)

                        NavigationLink(destination: Text("Upgrade Plan")) {
                            HStack {
                                Image(systemName: "arrow.up.circle.fill")
                                Text("Upgrade Plan")
                                Spacer()
                                Image(systemName: "chevron.right")
                            }
                            .font(.subheadline)
                            .padding()
                            .background(Color.blue.opacity(0.1))
                            .foregroundColor(.blue)
                            .cornerRadius(8)
                        }
                    }
                }

                // Settings Links
                VStack(alignment: .leading, spacing: 12) {
                    Text("Settings")
                        .font(.headline)

                    NavigationLink(destination: Text("API Keys")) {
                        HStack {
                            Image(systemName: "key.fill")
                            Text("API Keys")
                            Spacer()
                            Image(systemName: "chevron.right")
                        }
                        .font(.subheadline)
                        .padding()
                        .background(Color.gray.opacity(0.05))
                        .foregroundColor(.primary)
                        .cornerRadius(8)
                    }

                    NavigationLink(destination: Text("Security")) {
                        HStack {
                            Image(systemName: "lock.fill")
                            Text("Security")
                            Spacer()
                            Image(systemName: "chevron.right")
                        }
                        .font(.subheadline)
                        .padding()
                        .background(Color.gray.opacity(0.05))
                        .foregroundColor(.primary)
                        .cornerRadius(8)
                    }

                    NavigationLink(destination: Text("Preferences")) {
                        HStack {
                            Image(systemName: "slider.horizontal.3")
                            Text("Preferences")
                            Spacer()
                            Image(systemName: "chevron.right")
                        }
                        .font(.subheadline)
                        .padding()
                        .background(Color.gray.opacity(0.05))
                        .foregroundColor(.primary)
                        .cornerRadius(8)
                    }
                }

                Spacer()

                // Logout Button
                Button(action: { showLogoutAlert = true }) {
                    HStack {
                        Image(systemName: "arrow.right.circle.fill")
                        Text("Logout")
                    }
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color.red)
                    .foregroundColor(.white)
                    .cornerRadius(8)
                }
                .alert("Logout", isPresented: $showLogoutAlert) {
                    Button("Cancel", role: .cancel) {}
                    Button("Logout", role: .destructive) {
                        logout()
                    }
                } message: {
                    Text("Are you sure you want to logout?")
                }
            }
            .padding()
            .navigationTitle("Settings")
            .onAppear(perform: loadSettings)
        }
    }

    private func loadSettings() {
        isLoading = true
        Task {
            do {
                async let userResponse = sessionStore.transport.get("/api/auth/me")
                async let tierResponse = sessionStore.transport.get("/api/tiers/current")

                let userData = try await userResponse
                let tierData = try await tierResponse

                let userProfile = try JSONDecoder().decode(UserProfile.self, from: userData)
                let tierInfo = try JSONDecoder().decode(TierInfo.self, from: tierData)

                DispatchQueue.main.async {
                    user = userProfile
                    currentTier = tierInfo.tier
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func logout() {
        Task {
            do {
                _ = try await sessionStore.transport.post("/api/auth/logout", body: [:])
                DispatchQueue.main.async {
                    sessionStore.clear()
                }
            } catch {
                print("Logout failed: \(error)")
                DispatchQueue.main.async {
                    sessionStore.clear()
                }
            }
        }
    }

    private func tierBadge(_ tier: String) -> String {
        switch tier.lowercased() {
        case "pro": return "PRO"
        case "custom": return "CUSTOM"
        default: return "FREE"
        }
    }

    private func tierColor(_ tier: String) -> Color {
        switch tier.lowercased() {
        case "pro": return .orange
        case "custom": return .red
        default: return .blue
        }
    }
}

struct TierInfo: Decodable {
    let tier: String
}
