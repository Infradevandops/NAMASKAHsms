import SwiftUI
import SafariServices

struct WalletView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var balance: Decimal = 0
    @State private var transactions: [Transaction] = []
    @State private var isLoading = false
    @State private var showSafari = false
    @State private var paymentURL: URL?

    struct Transaction: Decodable, Identifiable {
        let id: String
        let type: String
        let amount: Decimal
        let description: String
        let createdAt: String

        enum CodingKeys: String, CodingKey {
            case id
            case type
            case amount
            case description
            case createdAt = "created_at"
        }
    }

    var body: some View {
        NavigationView {
            VStack(spacing: 16) {
                // Balance Card
                VStack(spacing: 8) {
                    Text("Balance")
                        .font(.caption)
                        .foregroundColor(.gray)
                    Text("$\(String(format: "%.2f", Double(balance.description) ?? 0))")
                        .font(.system(size: 32, weight: .bold))
                        .foregroundColor(.green)
                }
                .frame(maxWidth: .infinity)
                .padding()
                .background(Color.green.opacity(0.1))
                .cornerRadius(12)

                // Add Credits Button
                Button(action: addCredits) {
                    HStack {
                        Image(systemName: "plus.circle.fill")
                        Text("Add Credits")
                    }
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color.blue)
                    .foregroundColor(.white)
                    .cornerRadius(8)
                }

                // Transactions List
                VStack(alignment: .leading, spacing: 12) {
                    Text("Transaction History")
                        .font(.headline)

                    if transactions.isEmpty {
                        Text("No transactions yet")
                            .font(.caption)
                            .foregroundColor(.gray)
                            .frame(maxWidth: .infinity, alignment: .center)
                            .padding()
                    } else {
                        List {
                            ForEach(transactions) { transaction in
                                VStack(alignment: .leading, spacing: 4) {
                                    HStack {
                                        Text(transaction.description)
                                            .font(.subheadline)
                                        Spacer()
                                        Text("\(transaction.type == "credit" ? "+" : "-")$\(String(format: "%.2f", Double(transaction.amount.description) ?? 0))")
                                            .font(.subheadline)
                                            .foregroundColor(transaction.type == "credit" ? .green : .red)
                                    }
                                    Text(transaction.createdAt)
                                        .font(.caption)
                                        .foregroundColor(.gray)
                                }
                            }
                        }
                        .frame(height: 300)
                    }
                }

                Spacer()
            }
            .padding()
            .navigationTitle("Wallet")
            .onAppear(perform: loadWallet)
            .refreshable {
                await refreshWallet()
            }
            .sheet(isPresented: $showSafari) {
                if let url = paymentURL {
                    SafariView(url: url)
                }
            }
        }
    }

    private func loadWallet() {
        isLoading = true
        Task {
            do {
                async let balanceResponse = sessionStore.transport.get("/api/wallet/balance")
                async let transactionsResponse = sessionStore.transport.get("/api/wallet/transactions?limit=10")

                let balanceData = try await balanceResponse
                let transactionsData = try await transactionsResponse

                let balanceInfo = try JSONDecoder().decode(BalanceInfo.self, from: balanceData)
                let txns = try JSONDecoder().decode([Transaction].self, from: transactionsData)

                DispatchQueue.main.async {
                    balance = balanceInfo.balance
                    transactions = txns
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func refreshWallet() async {
        loadWallet()
    }

    private func addCredits() {
        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/wallet/paystack/initialize",
                    body: ["amount": 50]
                )
                let payment = try JSONDecoder().decode(PaymentInit.self, from: response)
                DispatchQueue.main.async {
                    paymentURL = URL(string: payment.authorizationUrl)
                    showSafari = true
                }
            } catch {
                print("Payment initialization failed: \(error)")
            }
        }
    }
}

struct BalanceInfo: Decodable {
    let balance: Decimal
}

struct PaymentInit: Decodable {
    let authorizationUrl: String

    enum CodingKeys: String, CodingKey {
        case authorizationUrl = "authorization_url"
    }
}

struct SafariView: UIViewControllerRepresentable {
    let url: URL

    func makeUIViewController(context: UIViewControllerRepresentableContext<SafariView>) -> SFSafariViewController {
        return SFSafariViewController(url: url)
    }

    func updateUIViewController(_ uiViewController: SFSafariViewController, context: UIViewControllerRepresentableContext<SafariView>) {}
}
