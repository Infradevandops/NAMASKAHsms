import SwiftUI

struct DashboardView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var user: UserProfile?
    @State private var balance: Decimal = 0
    @State private var recentVerifications: [VerificationHistory] = []
    @State private var isLoading = false

    struct UserProfile: Decodable {
        let id: String
        let email: String
        let tier: String
    }

    struct VerificationHistory: Decodable, Identifiable {
        let id: String
        let service: String
        let country: String
        let status: String
        let createdAt: String

        enum CodingKeys: String, CodingKey {
            case id
            case service
            case country
            case status
            case createdAt = "created_at"
        }
    }

    var body: some View {
        NavigationView {
            VStack(spacing: 16) {
                // Balance Card
                VStack(spacing: 8) {
                    Text("Available Credits")
                        .font(.caption)
                        .foregroundColor(.gray)
                    Text("$\(String(format: "%.2f", Double(balance.description) ?? 0))")
                        .font(.system(size: 32, weight: .bold))
                        .foregroundColor(.green)
                }
                .frame(maxWidth: .infinity)
                .padding()
                .background(Color.gray.opacity(0.1))
                .cornerRadius(12)

                // Tier Badge
                if let user = user {
                    HStack {
                        Text("Tier:")
                            .font(.caption)
                            .foregroundColor(.gray)
                        Text(user.tier.capitalized)
                            .font(.caption)
                            .padding(6)
                            .background(tierColor(user.tier))
                            .foregroundColor(.white)
                            .cornerRadius(4)
                        Spacer()
                    }
                }

                // Recent Verifications
                VStack(alignment: .leading, spacing: 12) {
                    Text("Recent Verifications")
                        .font(.headline)

                    if recentVerifications.isEmpty {
                        Text("No verifications yet")
                            .font(.caption)
                            .foregroundColor(.gray)
                            .frame(maxWidth: .infinity, alignment: .center)
                            .padding()
                    } else {
                        VStack(spacing: 8) {
                            ForEach(recentVerifications) { verification in
                                HStack {
                                    VStack(alignment: .leading, spacing: 4) {
                                        Text("\(verification.service.capitalized) • \(verification.country)")
                                            .font(.subheadline)
                                        Text(verification.createdAt)
                                            .font(.caption)
                                            .foregroundColor(.gray)
                                    }
                                    Spacer()
                                    Image(systemName: statusIcon(verification.status))
                                        .foregroundColor(statusColor(verification.status))
                                }
                                .padding(8)
                                .background(Color.gray.opacity(0.05))
                                .cornerRadius(6)
                            }
                        }
                    }
                }

                Spacer()
            }
            .padding()
            .navigationTitle("Dashboard")
            .onAppear(perform: loadDashboard)
            .refreshable {
                await refreshDashboard()
            }
        }
    }

    private func loadDashboard() {
        isLoading = true
        Task {
            do {
                async let userResponse = sessionStore.transport.get("/api/auth/me")
                async let balanceResponse = sessionStore.transport.get("/api/wallet/balance")
                async let historyResponse = sessionStore.transport.get("/api/verify/history?limit=5")

                let userData = try await userResponse
                let balanceData = try await balanceResponse
                let historyData = try await historyResponse

                let userProfile = try JSONDecoder().decode(UserProfile.self, from: userData)
                let balanceInfo = try JSONDecoder().decode(BalanceInfo.self, from: balanceData)
                let verifications = try JSONDecoder().decode([VerificationHistory].self, from: historyData)

                DispatchQueue.main.async {
                    user = userProfile
                    balance = balanceInfo.balance
                    recentVerifications = verifications
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func refreshDashboard() async {
        loadDashboard()
    }

    private func statusIcon(_ status: String) -> String {
        switch status {
        case "completed": return "checkmark.circle.fill"
        case "failed": return "xmark.circle.fill"
        default: return "clock.fill"
        }
    }

    private func statusColor(_ status: String) -> Color {
        switch status {
        case "completed": return .green
        case "failed": return .red
        default: return .orange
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

struct BalanceInfo: Decodable {
    let balance: Decimal
}
