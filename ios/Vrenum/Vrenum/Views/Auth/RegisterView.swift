import SwiftUI

struct RegisterView: View {
    @EnvironmentObject var session: SessionStore
    @Environment(\.dismiss) private var dismiss

    @State private var email = ""
    @State private var password = ""
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        VStack(spacing: 24) {
            Spacer()

            Text("Create Account")
                .font(.title.bold())

            VStack(spacing: 16) {
                TextField("Email", text: $email)
                    .textContentType(.emailAddress)
                    .keyboardType(.emailAddress)
                    .autocapitalization(.none)
                    .padding()
                    .background(.quaternary, in: RoundedRectangle(cornerRadius: 10))

                SecureField("Password", text: $password)
                    .textContentType(.newPassword)
                    .padding()
                    .background(.quaternary, in: RoundedRectangle(cornerRadius: 10))
            }

            if let error = errorMessage {
                Text(error)
                    .foregroundStyle(.red)
                    .font(.caption)
            }

            Button(action: register) {
                Group {
                    if isLoading {
                        ProgressView()
                    } else {
                        Text("Create Account")
                            .fontWeight(.semibold)
                    }
                }
                .frame(maxWidth: .infinity)
                .padding()
                .background(Color.accentColor)
                .foregroundStyle(.white)
                .clipShape(RoundedRectangle(cornerRadius: 10))
            }
            .disabled(isLoading || email.isEmpty || password.isEmpty)

            Spacer()
        }
        .padding(.horizontal, 32)
        .navigationTitle("Register")
    }

    private func register() {
        isLoading = true
        errorMessage = nil

        Task {
            defer { isLoading = false }
            do {
                var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/auth/register"))
                req.httpMethod = "POST"
                req.setValue("application/json", forHTTPHeaderField: "Content-Type")
                req.httpBody = try JSONSerialization.data(withJSONObject: [
                    "email": email,
                    "password": password,
                ])

                let (data, resp) = try await URLSession.shared.data(for: req)
                guard let http = resp as? HTTPURLResponse else { return }

                if http.statusCode == 400 {
                    let body = try? JSONDecoder().decode(ErrorBody.self, from: data)
                    errorMessage = body?.detail ?? "Email already registered"
                    return
                }
                guard http.statusCode == 200 else {
                    errorMessage = "Registration failed (\(http.statusCode))"
                    return
                }

                // Registration succeeded — go back to login
                await MainActor.run { dismiss() }
            } catch {
                errorMessage = error.localizedDescription
            }
        }
    }
}

private struct ErrorBody: Decodable { let detail: String? }
