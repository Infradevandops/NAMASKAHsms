import SwiftUI

struct VerifyView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var selectedService = "whatsapp"
    @State private var selectedCountry = "US"
    @State private var services: [ServiceInfo] = []
    @State private var countries: [CountryInfo] = []
    @State private var verificationId: String?
    @State private var phoneNumber: String?
    @State private var messages: [SMSMessage] = []
    @State private var isLoading = false
    @State private var pollTimer: Timer?

    struct ServiceInfo: Decodable, Identifiable {
        let id: String
        let name: String
        let cost: Decimal
    }

    struct CountryInfo: Decodable, Identifiable {
        let id: String
        let code: String
        let name: String
    }

    struct SMSMessage: Decodable, Identifiable {
        let id: String
        let code: String
        let sender: String
        let receivedAt: String

        enum CodingKeys: String, CodingKey {
            case id
            case code
            case sender
            case receivedAt = "received_at"
        }
    }

    var body: some View {
        NavigationView {
            VStack(spacing: 16) {
                if phoneNumber == nil {
                    // Selection screen
                    VStack(spacing: 12) {
                        Picker("Service", selection: $selectedService) {
                            ForEach(services) { service in
                                Text("\(service.name) ($\(String(format: "%.2f", Double(service.cost.description) ?? 0)))").tag(service.id)
                            }
                        }
                        .pickerStyle(.segmented)

                        Picker("Country", selection: $selectedCountry) {
                            ForEach(countries) { country in
                                Text(country.code).tag(country.code)
                            }
                        }
                        .pickerStyle(.segmented)

                        Button(action: requestNumber) {
                            if isLoading {
                                ProgressView()
                            } else {
                                Text("Get Number")
                            }
                        }
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.blue)
                        .foregroundColor(.white)
                        .cornerRadius(8)
                        .disabled(isLoading)
                    }
                    .padding()
                } else {
                    // Number display screen
                    VStack(spacing: 16) {
                        VStack(spacing: 8) {
                            Text("Your Number")
                                .font(.caption)
                                .foregroundColor(.gray)
                            Text(phoneNumber ?? "")
                                .font(.system(size: 24, weight: .bold, design: .monospaced))
                            Button(action: copyNumber) {
                                HStack {
                                    Image(systemName: "doc.on.doc")
                                    Text("Copy")
                                }
                                .font(.caption)
                            }
                        }
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.green.opacity(0.1))
                        .cornerRadius(12)

                        VStack(alignment: .leading, spacing: 12) {
                            Text("Messages")
                                .font(.headline)

                            if messages.isEmpty {
                                Text("Waiting for SMS...")
                                    .font(.caption)
                                    .foregroundColor(.gray)
                                    .frame(maxWidth: .infinity, alignment: .center)
                                    .padding()
                            } else {
                                VStack(spacing: 8) {
                                    ForEach(messages) { message in
                                        VStack(alignment: .leading, spacing: 4) {
                                            HStack {
                                                Text(message.sender)
                                                    .font(.caption)
                                                    .foregroundColor(.gray)
                                                Spacer()
                                                Text(message.receivedAt)
                                                    .font(.caption2)
                                                    .foregroundColor(.gray)
                                            }
                                            Text(message.code)
                                                .font(.system(.body, design: .monospaced))
                                                .padding(8)
                                                .background(Color.gray.opacity(0.1))
                                                .cornerRadius(6)
                                        }
                                        .padding(8)
                                        .background(Color.blue.opacity(0.05))
                                        .cornerRadius(6)
                                    }
                                }
                            }
                        }

                        Button(action: cancelVerification) {
                            Text("Cancel")
                                .frame(maxWidth: .infinity)
                                .padding()
                                .background(Color.red)
                                .foregroundColor(.white)
                                .cornerRadius(8)
                        }

                        Spacer()
                    }
                    .padding()
                }
            }
            .navigationTitle("Verify")
            .onAppear(perform: loadServices)
        }
    }

    private func loadServices() {
        Task {
            do {
                async let servicesResponse = sessionStore.transport.get("/api/services")
                async let countriesResponse = sessionStore.transport.get("/api/countries")

                let servicesData = try await servicesResponse
                let countriesData = try await countriesResponse

                let loadedServices = try JSONDecoder().decode([ServiceInfo].self, from: servicesData)
                let loadedCountries = try JSONDecoder().decode([CountryInfo].self, from: countriesData)

                DispatchQueue.main.async {
                    services = loadedServices
                    countries = loadedCountries
                }
            } catch {
                print("Failed to load services: \(error)")
            }
        }
    }

    private func requestNumber() {
        isLoading = true
        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/verify/create",
                    body: ["service": selectedService, "country": selectedCountry]
                )
                let result = try JSONDecoder().decode(VerificationResult.self, from: response)
                DispatchQueue.main.async {
                    verificationId = result.id
                    phoneNumber = result.phoneNumber
                    isLoading = false
                    startPolling()
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func startPolling() {
        pollTimer = Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { _ in
            checkStatus()
        }
    }

    private func checkStatus() {
        guard let id = verificationId else { return }
        Task {
            do {
                let response = try await sessionStore.transport.get("/api/verify/\(id)/messages")
                let msgs = try JSONDecoder().decode([SMSMessage].self, from: response)
                DispatchQueue.main.async {
                    messages = msgs
                }
            } catch {
                print("Status check failed: \(error)")
            }
        }
    }

    private func copyNumber() {
        if let number = phoneNumber {
            UIPasteboard.general.string = number
        }
    }

    private func cancelVerification() {
        guard let id = verificationId else { return }
        Task {
            do {
                _ = try await sessionStore.transport.post("/api/verify/\(id)/cancel", body: [:])
                DispatchQueue.main.async {
                    verificationId = nil
                    phoneNumber = nil
                    messages = []
                    pollTimer?.invalidate()
                }
            } catch {
                print("Cancel failed: \(error)")
            }
        }
    }
}

struct VerificationResult: Decodable {
    let id: String
    let phoneNumber: String

    enum CodingKeys: String, CodingKey {
        case id
        case phoneNumber = "phone_number"
    }
}
