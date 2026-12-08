import SwiftUI

struct WalletView: View {
    @EnvironmentObject var session: SessionStore
    @State private var balance: Double = 0
    @State private var transactions: [Transaction] = []
    @State private var depositAmount: String = ""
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
                .background(.green.opacity(0.1), in: RoundedRectangle(cornerRadius: 12))

                VStack(spacing: 12) {
                    Text("Add Credits")
                        .font(.headline)

                    TextField("Amount (USD)", text: $depositAmount)
                        .keyboardType(.decimalPad)
                        .padding()
                        .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))

                    Button(action: { Task { await initializePayment() } }) {
                        Group {
                            if isLoading {
                                ProgressView()
                            } else {
                                Text("Proceed to Payment")
                                    .fontWeight(.semibold)
                            }
                        }
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.accentColor)
                        .foregroundStyle(.white)
                        .clipShape(RoundedRectangle(cornerRadius: 10))
                    }
                    .disabled(isLoading || depositAmount.isEmpty)
                }
                .padding()

                VStack(alignment: .leading, spacing: 12) {
                    Text("Transaction History")
                        .font(.headline)

                    if transactions.isEmpty {
                        Text("No transactions yet")
                            .foregroundStyle(.secondary)
                            .frame(maxWidth: .infinity, alignment: .center)
                            .padding()
                    } else {
                        ForEach(transactions, id: \.id) { tx in
                            HStack {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text(tx.description)
                                        .font(.subheadline.bold())
                                    Text(tx.date)
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                }
                                Spacer()
                                Text(String(format: "%+.2f", tx.amount))
                                    .font(.subheadline.bold())
                                    .foregroundStyle(tx.amount > 0 ? .green : .red)
                            }
                            .padding()
                            .background(.gray.opacity(0.1), in: RoundedRectangle(cornerRadius: 8))
                        }
                    }
                }
                .padding()

                Spacer()
            }
            .navigationTitle("Wallet")
            .onAppear { Task { await loadWallet() } }
        }
    }

    private func loadWallet() async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/wallet/balance"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(BalanceResponse.self, from: data)
                await MainActor.run { balance = body.balance }
            }

            req = URLRequest(url: Config.baseURL.appendingPathComponent("api/wallet/transactions"))
            req.httpMethod = "GET"
            let (data2, resp2) = try await session.perform(req)
            if resp2.statusCode == 200 {
                let body = try JSONDecoder().decode(TransactionsResponse.self, from: data2)
                await MainActor.run { transactions = body.transactions }
            }
        } catch {}
    }

    private func initializePayment() async {
        guard let amount = Double(depositAmount) else { return }
        isLoading = true
        defer { isLoading = false }

        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/wallet/paystack/initialize"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: ["amount_usd": amount])

            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(PaymentInitResponse.self, from: data)
                if let url = URL(string: body.authorizationUrl) {
                    await MainActor.run { UIApplication.shared.open(url) }
                }
            }
        } catch {}
    }
}

struct Transaction: Decodable {
    let id: String
    let amount: Double
    let description: String
    let date: String
}

struct TransactionsResponse: Decodable {
    let transactions: [Transaction]
}

struct PaymentInitResponse: Decodable {
    let authorizationUrl: String
    enum CodingKeys: String, CodingKey {
        case authorizationUrl = "authorization_url"
    }
}
