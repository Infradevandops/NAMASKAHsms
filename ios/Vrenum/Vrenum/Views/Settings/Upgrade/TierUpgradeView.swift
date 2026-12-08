import SwiftUI
import SafariServices

struct TierUpgradeView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var currentTier: String = "freemium"
    @State private var tiers: [TierInfo] = []
    @State private var isLoading = false
    @State private var showSafari = false
    @State private var paymentURL: URL?

    struct TierInfo: Decodable {
        let name: String
        let price: Double
        let features: [String]
    }

    var body: some View {
        VStack(spacing: 16) {
            Text("Upgrade Your Plan")
                .font(.headline)

            Text("Current: \(currentTier.capitalized)")
                .font(.subheadline)
                .foregroundColor(.gray)

            ScrollView {
                VStack(spacing: 12) {
                    ForEach(tiers, id: \.name) { tier in
                        TierCard(tier: tier, isCurrent: tier.name.lowercased() == currentTier) {
                            upgradeTier(tier)
                        }
                    }
                }
            }

            if isLoading {
                ProgressView()
            }
        }
        .padding()
        .onAppear(perform: loadTiers)
        .sheet(isPresented: $showSafari) {
            if let url = paymentURL {
                SafariView(url: url)
            }
        }
    }

    private func loadTiers() {
        isLoading = true
        Task {
            do {
                let response = try await sessionStore.transport.get("/api/tiers")
                let tiersData = try JSONDecoder().decode([TierInfo].self, from: response)
                DispatchQueue.main.async {
                    tiers = tiersData
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func upgradeTier(_ tier: TierInfo) {
        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/tiers/upgrade",
                    body: ["tier": tier.name]
                )
                let payment = try JSONDecoder().decode(PaymentInit.self, from: response)
                DispatchQueue.main.async {
                    paymentURL = URL(string: payment.authorizationUrl)
                    showSafari = true
                }
            } catch {
                print("Upgrade failed: \(error)")
            }
        }
    }
}

struct TierCard: View {
    let tier: TierUpgradeView.TierInfo
    let isCurrent: Bool
    let onUpgrade: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                VStack(alignment: .leading) {
                    Text(tier.name.capitalized)
                        .font(.headline)
                    Text("$\(String(format: "%.2f", tier.price))/mo")
                        .font(.subheadline)
                        .foregroundColor(.gray)
                }
                Spacer()
                if isCurrent {
                    Text("Current")
                        .font(.caption)
                        .padding(6)
                        .background(Color.green)
                        .foregroundColor(.white)
                        .cornerRadius(4)
                }
            }

            VStack(alignment: .leading, spacing: 6) {
                ForEach(tier.features, id: \.self) { feature in
                    HStack {
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundColor(.green)
                        Text(feature)
                            .font(.caption)
                    }
                }
            }

            if !isCurrent {
                Button(action: onUpgrade) {
                    Text("Upgrade")
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.blue)
                        .foregroundColor(.white)
                        .cornerRadius(8)
                }
            }
        }
        .padding()
        .border(Color.gray.opacity(0.3))
        .cornerRadius(8)
    }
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
