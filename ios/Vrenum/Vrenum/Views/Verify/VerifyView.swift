import SwiftUI

struct VerifyView: View {
    @EnvironmentObject var session: SessionStore
    @State private var selectedService: String = ""
    @State private var selectedCountry: String = "US"
    @State private var services: [ServiceOption] = []
    @State private var verificationId: String?
    @State private var phoneNumber: String?
    @State private var smsCode: String?
    @State private var isLoading = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 16) {
                if let phoneNumber = phoneNumber {
                    VStack(spacing: 16) {
                        Text("Your Number")
                            .font(.headline)

                        VStack(spacing: 8) {
                            Text(phoneNumber)
                                .font(.title.bold())
                                .textSelection(.enabled)

                            Button(action: { UIPasteboard.general.string = phoneNumber }) {
                                Label("Copy", systemImage: "doc.on.doc")
                            }
                            .buttonStyle(.bordered)
                        }
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(.blue.opacity(0.1), in: RoundedRectangle(cornerRadius: 12))

                        if let code = smsCode {
                            VStack(spacing: 8) {
                                Text("SMS Code")
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                                Text(code)
                                    .font(.title2.bold())
                                    .textSelection(.enabled)
                            }
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(.green.opacity(0.1), in: RoundedRectangle(cornerRadius: 12))
                        } else {
                            ProgressView()
                                .frame(maxWidth: .infinity)
                                .padding()
                        }

                        Button("Cancel") {
                            phoneNumber = nil
                            verificationId = nil
                            smsCode = nil
                        }
                        .buttonStyle(.bordered)

                        Spacer()
                    }
                    .padding()
                } else {
                    VStack(spacing: 16) {
                        Picker("Country", selection: $selectedCountry) {
                            Text("United States").tag("US")
                            Text("United Kingdom").tag("GB")
                            Text("Canada").tag("CA")
                        }
                        .pickerStyle(.segmented)

                        Picker("Service", selection: $selectedService) {
                            Text("Select a service").tag("")
                            ForEach(services, id: \.id) { service in
                                Text(service.name).tag(service.id)
                            }
                        }

                        if !selectedService.isEmpty {
                            Button(action: { Task { await purchaseNumber() } }) {
                                Group {
                                    if isLoading {
                                        ProgressView()
                                    } else {
                                        Text("Get Number")
                                            .fontWeight(.semibold)
                                    }
                                }
                                .frame(maxWidth: .infinity)
                                .padding()
                                .background(Color.accentColor)
                                .foregroundStyle(.white)
                                .clipShape(RoundedRectangle(cornerRadius: 10))
                            }
                            .disabled(isLoading)
                        }

                        Spacer()
                    }
                    .padding()
                    .onAppear { Task { await loadServices() } }
                }
            }
            .navigationTitle("Verify")
        }
    }

    private func loadServices() async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/services"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(ServicesResponse.self, from: data)
                await MainActor.run { services = body.services }
            }
        } catch {}
    }

    private func purchaseNumber() async {
        isLoading = true
        defer { isLoading = false }

        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/verify/request"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: [
                "service": selectedService,
                "country": selectedCountry,
                "capability": "sms",
            ])

            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 201 {
                let body = try JSONDecoder().decode(VerificationResponse.self, from: data)
                await MainActor.run {
                    verificationId = body.verificationId
                    phoneNumber = body.phoneNumber
                }
                await pollForSMS(verificationId: body.verificationId)
            }
        } catch {}
    }

    private func pollForSMS(verificationId: String) async {
        for _ in 0..<60 {
            try? await Task.sleep(nanoseconds: 5_000_000_000)

            do {
                var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/verify/\(verificationId)/messages"))
                req.httpMethod = "GET"
                let (data, resp) = try await session.perform(req)
                if resp.statusCode == 200 {
                    let body = try JSONDecoder().decode(MessagesResponse.self, from: data)
                    if let code = body.messages.first?.code {
                        await MainActor.run { smsCode = code }
                        return
                    }
                }
            } catch { continue }
        }
    }
}

struct ServiceOption: Decodable {
    let id: String
    let name: String
}

struct ServicesResponse: Decodable {
    let services: [ServiceOption]
}

struct VerificationResponse: Decodable {
    let verificationId: String
    let phoneNumber: String
    enum CodingKeys: String, CodingKey {
        case verificationId = "verification_id"
        case phoneNumber = "phone_number"
    }
}

struct Message: Decodable {
    let code: String
}

struct MessagesResponse: Decodable {
    let messages: [Message]
}
