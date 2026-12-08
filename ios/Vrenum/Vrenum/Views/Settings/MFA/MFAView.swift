import SwiftUI

struct MFAView: View {
    @EnvironmentObject var session: SessionStore
    @State private var mfaEnabled = false
    @State private var showSetup = false
    @State private var qrCode: String?
    @State private var verifyCode = ""
    @State private var isLoading = false

    var body: some View {
        VStack(spacing: 16) {
            VStack(alignment: .leading, spacing: 8) {
                Text("Two-Factor Authentication")
                    .font(.headline)
                Text(mfaEnabled ? "Enabled" : "Disabled")
                    .font(.caption)
                    .foregroundStyle(mfaEnabled ? .green : .red)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding()
            .background(.gray.opacity(0.1), in: RoundedRectangle(cornerRadius: 8))

            if mfaEnabled {
                Button(action: { Task { await disable() } }) {
                    Text("Disable MFA")
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.red)
                        .foregroundStyle(.white)
                        .clipShape(RoundedRectangle(cornerRadius: 10))
                }
            } else {
                Button(action: { Task { await setup() } }) {
                    Text("Enable MFA")
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.accentColor)
                        .foregroundStyle(.white)
                        .clipShape(RoundedRectangle(cornerRadius: 10))
                }
            }

            if let qr = qrCode {
                VStack(spacing: 12) {
                    Text("Scan with Authenticator App")
                        .font(.caption)
                    Image(uiImage: generateQRCode(qr) ?? UIImage())
                        .resizable()
                        .scaledToFit()
                        .frame(height: 200)

                    TextField("6-digit code", text: $verifyCode)
                        .keyboardType(.numberPad)
                        .padding()
                        .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))

                    Button(action: { Task { await verify() } }) {
                        Text("Verify")
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color.accentColor)
                            .foregroundStyle(.white)
                            .clipShape(RoundedRectangle(cornerRadius: 10))
                    }
                    .disabled(verifyCode.count != 6)
                }
                .padding()
            }

            Spacer()
        }
        .padding()
    }

    private func setup() async {
        isLoading = true
        defer { isLoading = false }
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/mfa/setup"))
            req.httpMethod = "POST"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(MFASetupResponse.self, from: data)
                await MainActor.run { qrCode = body.qrCode }
            }
        } catch {}
    }

    private func verify() async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/mfa/verify"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: ["code": verifyCode])
            let (_, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                await MainActor.run { mfaEnabled = true; qrCode = nil; verifyCode = "" }
            }
        } catch {}
    }

    private func disable() async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/mfa/disable"))
            req.httpMethod = "POST"
            let (_, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                await MainActor.run { mfaEnabled = false }
            }
        } catch {}
    }

    private func generateQRCode(_ string: String) -> UIImage? {
        let data = string.data(using: .utf8)
        if let filter = CIFilter(name: "CIQRCodeGenerator") {
            filter.setValue(data, forKey: "inputMessage")
            if let output = filter.outputImage {
                return UIImage(ciImage: output)
            }
        }
        return nil
    }
}

struct MFASetupResponse: Decodable {
    let qrCode: String
}
