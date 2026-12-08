import SwiftUI

struct DashboardView: View {
    @EnvironmentObject var session: SessionStore
    @State private var balance: Double = 0
    @State private var recentVerifications: [VerificationSummary] = []
    @State private var isLoading = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 16) {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Available Balance")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    Text(String(format: "$%.2f", balance))
                        .font(.title.bold())
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding()
                .background(.blue.opacity(0.1), in: RoundedRectangle(cornerRadius: 12))

                VStack(alignment: .leading, spacing: 12) {
                    Text("Recent Verifications")
                        .font(.headline)

                    if isLoading {
                        ProgressView()
                    } else if recentVerifications.isEmpty {
                        Text("No verifications yet")
                            .foregroundStyle(.secondary)
                            .frame(maxWidth: .infinity, alignment: .center)
                            .padding()
                    } else {
                        ForEach(recentVerifications, id: \.id) { v in
                            HStack {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text(v.service)
                                        .font(.subheadline.bold())
                                    Text(v.country)
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                }
                                Spacer()
                                VStack(alignment: .trailing, spacing: 4) {
                                    Text(String(format: "$%.2f", v.cost))
                                        .font(.subheadline.bold())
                                    Text(v.status)
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                }
                            }
                            .padding()
                            .background(.gray.opacity(0.1), in: RoundedRectangle(cornerRadius: 8))
                        }
                    }
                }

                Spacer()
            }
            .padding()
            .navigationTitle("Dashboard")
            .onAppear { Task { await loadDashboard() } }
        }
    }

    private func loadDashboard() async {
        isLoading = true
        defer { isLoading = false }

        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/wallet/balance"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(BalanceResponse.self, from: data)
                await MainActor.run { balance = body.balance }
            }

            req = URLRequest(url: Config.baseURL.appendingPathComponent("api/verify/history"))
            req.httpMethod = "GET"
            let (data2, resp2) = try await session.perform(req)
            if resp2.statusCode == 200 {
                let body = try JSONDecoder().decode(VerificationHistoryResponse.self, from: data2)
                await MainActor.run { recentVerifications = Array(body.verifications.prefix(5)) }
            }
        } catch {}
    }
}

struct VerificationSummary: Decodable {
    let id: String
    let service: String
    let country: String
    let cost: Double
    let status: String
}

struct BalanceResponse: Decodable {
    let balance: Double
}

struct VerificationHistoryResponse: Decodable {
    let verifications: [VerificationSummary]
}
