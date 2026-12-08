import SwiftUI

struct MFAView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var mfaEnabled = false
    @State private var showSetup = false
    @State private var qrCodeImage: UIImage?
    @State private var secret: String?
    @State private var verificationCode = ""
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        VStack(spacing: 16) {
            Text("Two-Factor Authentication")
                .font(.headline)

            if mfaEnabled {
                VStack(spacing: 12) {
                    HStack {
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundColor(.green)
                        Text("MFA Enabled")
                            .font(.subheadline)
                    }

                    Button(action: disableMFA) {
                        Text("Disable MFA")
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color.red)
                            .foregroundColor(.white)
                            .cornerRadius(8)
                    }
                }
            } else {
                Button(action: { showSetup = true }) {
                    Text("Enable MFA")
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.green)
                        .foregroundColor(.white)
                        .cornerRadius(8)
                }
            }

            if let error = errorMessage {
                Text(error)
                    .foregroundColor(.red)
                    .font(.caption)
            }
        }
        .padding()
        .sheet(isPresented: $showSetup) {
            MFASetupSheet(
                qrCodeImage: $qrCodeImage,
                secret: $secret,
                verificationCode: $verificationCode,
                isLoading: $isLoading,
                errorMessage: $errorMessage,
                onVerify: verifyMFA,
                onCancel: { showSetup = false }
            )
        }
        .onAppear(perform: loadMFAStatus)
    }

    private func loadMFAStatus() {
        Task {
            do {
                let response = try await sessionStore.transport.get("/api/mfa/status")
                let status = try JSONDecoder().decode(MFAStatus.self, from: response)
                DispatchQueue.main.async {
                    mfaEnabled = status.enabled
                }
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Failed to load MFA status"
                }
            }
        }
    }

    private func setupMFA() {
        isLoading = true
        Task {
            do {
                let response = try await sessionStore.transport.post("/api/mfa/setup", body: [:])
                let setup = try JSONDecoder().decode(MFASetup.self, from: response)
                DispatchQueue.main.async {
                    secret = setup.secret
                    qrCodeImage = generateQRCode(setup.qrCode)
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Setup failed: \(error.localizedDescription)"
                    isLoading = false
                }
            }
        }
    }

    private func verifyMFA() {
        isLoading = true
        Task {
            do {
                let body: [String: Any] = [
                    "code": verificationCode,
                    "secret": secret ?? ""
                ]
                let response = try await sessionStore.transport.post("/api/mfa/verify", body: body)
                let result = try JSONDecoder().decode(MFAVerifyResult.self, from: response)
                DispatchQueue.main.async {
                    if result.success {
                        mfaEnabled = true
                        showSetup = false
                        verificationCode = ""
                    } else {
                        errorMessage = "Invalid code"
                    }
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Verification failed: \(error.localizedDescription)"
                    isLoading = false
                }
            }
        }
    }

    private func disableMFA() {
        Task {
            do {
                _ = try await sessionStore.transport.post("/api/mfa/disable", body: [:])
                DispatchQueue.main.async {
                    mfaEnabled = false
                }
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Failed to disable MFA"
                }
            }
        }
    }

    private func generateQRCode(_ data: String) -> UIImage? {
        let data = data.data(using: .utf8)
        if let filter = CIFilter(name: "CIQRCodeGenerator") {
            filter.setValue(data, forKey: "inputMessage")
            if let output = filter.outputImage {
                let transform = CGAffineTransform(scaleX: 10, y: 10)
                let scaled = output.transformed(by: transform)
                return UIImage(ciImage: scaled)
            }
        }
        return nil
    }
}

struct MFASetupSheet: View {
    @Binding var qrCodeImage: UIImage?
    @Binding var secret: String?
    @Binding var verificationCode: String
    @Binding var isLoading: Bool
    @Binding var errorMessage: String?
    let onVerify: () -> Void
    let onCancel: () -> Void

    var body: some View {
        NavigationView {
            VStack(spacing: 16) {
                Text("Scan with Authenticator App")
                    .font(.headline)

                if let qrImage = qrCodeImage {
                    Image(uiImage: qrImage)
                        .resizable()
                        .scaledToFit()
                        .frame(width: 200, height: 200)
                }

                TextField("Verification Code", text: $verificationCode)
                    .textFieldStyle(.roundedBorder)
                    .keyboardType(.numberPad)

                if let error = errorMessage {
                    Text(error)
                        .foregroundColor(.red)
                        .font(.caption)
                }

                Button(action: onVerify) {
                    if isLoading {
                        ProgressView()
                    } else {
                        Text("Verify")
                    }
                }
                .frame(maxWidth: .infinity)
                .padding()
                .background(Color.blue)
                .foregroundColor(.white)
                .cornerRadius(8)
                .disabled(isLoading || verificationCode.isEmpty)

                Spacer()
            }
            .padding()
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button("Cancel", action: onCancel)
                }
            }
        }
    }
}

struct MFAStatus: Decodable {
    let enabled: Bool
}

struct MFASetup: Decodable {
    let secret: String
    let qrCode: String
}

struct MFAVerifyResult: Decodable {
    let success: Bool
}
