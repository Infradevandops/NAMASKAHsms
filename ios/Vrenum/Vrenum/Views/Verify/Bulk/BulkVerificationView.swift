import SwiftUI

struct BulkVerificationView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var phoneNumbers = ""
    @State private var selectedService = "whatsapp"
    @State private var selectedCountry = "US"
    @State private var isProcessing = false
    @State private var progress: Double = 0
    @State private var results: [BulkResult] = []
    @State private var showResults = false

    struct BulkResult: Identifiable {
        let id = UUID()
        let phoneNumber: String
        let status: String
        let number: String?
        let error: String?
    }

    var body: some View {
        VStack(spacing: 16) {
            Text("Bulk Verification")
                .font(.headline)

            if !showResults {
                VStack(spacing: 12) {
                    Picker("Service", selection: $selectedService) {
                        Text("WhatsApp").tag("whatsapp")
                        Text("Telegram").tag("telegram")
                        Text("Discord").tag("discord")
                    }
                    .pickerStyle(.segmented)

                    Picker("Country", selection: $selectedCountry) {
                        Text("US").tag("US")
                        Text("UK").tag("UK")
                        Text("IN").tag("IN")
                    }
                    .pickerStyle(.segmented)

                    TextEditor(text: $phoneNumbers)
                        .border(Color.gray.opacity(0.3))
                        .frame(height: 120)
                        .overlay(
                            Text("Enter phone numbers\n(one per line)")
                                .foregroundColor(.gray)
                                .opacity(phoneNumbers.isEmpty ? 1 : 0)
                                .padding(8),
                            alignment: .topLeading
                        )

                    Button(action: startBulkVerification) {
                        if isProcessing {
                            ProgressView()
                        } else {
                            Text("Start Verification")
                        }
                    }
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color.blue)
                    .foregroundColor(.white)
                    .cornerRadius(8)
                    .disabled(isProcessing || phoneNumbers.isEmpty)

                    if isProcessing {
                        VStack(spacing: 8) {
                            ProgressView(value: progress)
                            Text("\(Int(progress * 100))%")
                                .font(.caption)
                                .foregroundColor(.gray)
                        }
                    }
                }
            } else {
                List {
                    ForEach(results) { result in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(result.phoneNumber)
                                .font(.headline)
                            HStack {
                                Image(systemName: result.status == "success" ? "checkmark.circle.fill" : "xmark.circle.fill")
                                    .foregroundColor(result.status == "success" ? .green : .red)
                                Text(result.status.capitalized)
                                    .font(.caption)
                            }
                            if let number = result.number {
                                Text("Number: \(number)")
                                    .font(.caption)
                                    .foregroundColor(.gray)
                            }
                            if let error = result.error {
                                Text("Error: \(error)")
                                    .font(.caption)
                                    .foregroundColor(.red)
                            }
                        }
                    }
                }

                Button(action: { showResults = false; results = [] }) {
                    Text("New Batch")
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.blue)
                        .foregroundColor(.white)
                        .cornerRadius(8)
                }
            }

            Spacer()
        }
        .padding()
    }

    private func startBulkVerification() {
        isProcessing = true
        progress = 0
        results = []

        let numbers = phoneNumbers
            .split(separator: "\n")
            .map { String($0).trimmingCharacters(in: .whitespaces) }
            .filter { !$0.isEmpty }

        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/verify/bulk",
                    body: [
                        "phone_numbers": numbers,
                        "service": selectedService,
                        "country": selectedCountry
                    ]
                )
                let bulkResults = try JSONDecoder().decode([BulkResultData].self, from: response)
                DispatchQueue.main.async {
                    results = bulkResults.map { data in
                        BulkResult(
                            phoneNumber: data.phoneNumber,
                            status: data.status,
                            number: data.number,
                            error: data.error
                        )
                    }
                    isProcessing = false
                    progress = 1.0
                    showResults = true
                }
            } catch {
                DispatchQueue.main.async {
                    isProcessing = false
                }
            }
        }
    }
}

struct BulkResultData: Decodable {
    let phoneNumber: String
    let status: String
    let number: String?
    let error: String?

    enum CodingKeys: String, CodingKey {
        case phoneNumber = "phone_number"
        case status
        case number
        case error
    }
}
