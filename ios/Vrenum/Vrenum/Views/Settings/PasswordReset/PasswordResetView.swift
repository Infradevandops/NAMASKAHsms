import SwiftUI

struct PasswordResetView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var email = ""
    @State private var newPassword = ""
    @State private var confirmPassword = ""
    @State private var resetCode = ""
    @State private var step: ResetStep = .requestCode
    @State private var isLoading = false
    @State private var errorMessage: String?
    @State private var successMessage: String?

    enum ResetStep {
        case requestCode
        case enterCode
        case newPassword
    }

    var body: some View {
        VStack(spacing: 16) {
            Text("Reset Password")
                .font(.headline)

            switch step {
            case .requestCode:
                requestCodeView
            case .enterCode:
                enterCodeView
            case .newPassword:
                newPasswordView
            }

            if let error = errorMessage {
                Text(error)
                    .foregroundColor(.red)
                    .font(.caption)
            }

            if let success = successMessage {
                Text(success)
                    .foregroundColor(.green)
                    .font(.caption)
            }
        }
        .padding()
    }

    private var requestCodeView: some View {
        VStack(spacing: 12) {
            TextField("Email", text: $email)
                .textFieldStyle(.roundedBorder)
                .keyboardType(.emailAddress)

            Button(action: requestResetCode) {
                if isLoading {
                    ProgressView()
                } else {
                    Text("Send Reset Code")
                }
            }
            .frame(maxWidth: .infinity)
            .padding()
            .background(Color.blue)
            .foregroundColor(.white)
            .cornerRadius(8)
            .disabled(isLoading || email.isEmpty)
        }
    }

    private var enterCodeView: some View {
        VStack(spacing: 12) {
            TextField("Reset Code", text: $resetCode)
                .textFieldStyle(.roundedBorder)
                .keyboardType(.numberPad)

            Button(action: verifyResetCode) {
                if isLoading {
                    ProgressView()
                } else {
                    Text("Verify Code")
                }
            }
            .frame(maxWidth: .infinity)
            .padding()
            .background(Color.blue)
            .foregroundColor(.white)
            .cornerRadius(8)
            .disabled(isLoading || resetCode.isEmpty)

            Button(action: { step = .requestCode }) {
                Text("Back")
            }
        }
    }

    private var newPasswordView: some View {
        VStack(spacing: 12) {
            SecureField("New Password", text: $newPassword)
                .textFieldStyle(.roundedBorder)

            SecureField("Confirm Password", text: $confirmPassword)
                .textFieldStyle(.roundedBorder)

            Button(action: resetPassword) {
                if isLoading {
                    ProgressView()
                } else {
                    Text("Reset Password")
                }
            }
            .frame(maxWidth: .infinity)
            .padding()
            .background(Color.green)
            .foregroundColor(.white)
            .cornerRadius(8)
            .disabled(isLoading || newPassword.isEmpty || newPassword != confirmPassword)
        }
    }

    private func requestResetCode() {
        isLoading = true
        errorMessage = nil
        Task {
            do {
                _ = try await sessionStore.transport.post(
                    "/api/auth/password-reset/request",
                    body: ["email": email]
                )
                DispatchQueue.main.async {
                    step = .enterCode
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Failed to send reset code"
                    isLoading = false
                }
            }
        }
    }

    private func verifyResetCode() {
        isLoading = true
        errorMessage = nil
        Task {
            do {
                _ = try await sessionStore.transport.post(
                    "/api/auth/password-reset/verify",
                    body: ["email": email, "code": resetCode]
                )
                DispatchQueue.main.async {
                    step = .newPassword
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Invalid code"
                    isLoading = false
                }
            }
        }
    }

    private func resetPassword() {
        isLoading = true
        errorMessage = nil
        Task {
            do {
                _ = try await sessionStore.transport.post(
                    "/api/auth/password-reset/confirm",
                    body: ["email": email, "code": resetCode, "password": newPassword]
                )
                DispatchQueue.main.async {
                    successMessage = "Password reset successfully"
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Reset failed"
                    isLoading = false
                }
            }
        }
    }
}
