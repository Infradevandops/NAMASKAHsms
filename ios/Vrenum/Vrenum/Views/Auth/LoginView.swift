import SwiftUI

struct LoginView: View {
    @EnvironmentObject var session: SessionStore

    @State private var email = ""
    @State private var password = ""
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        NavigationStack {
            VStack(spacing: 24) {
                Spacer()

                Text("Vrenum")
                    .font(.largeTitle.bold())

                Text("SMS Verification Platform")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)

                VStack(spacing: 16) {
                    TextField("Email", text: $email)
                        .textContentType(.emailAddress)
                        .keyboardType(.emailAddress)
                        .autocapitalization(.none)
                        .padding()
                        .background(.quaternary, in: RoundedRectangle(cornerRadius: 10))

                    SecureField("Password", text: $password)
                        .textContentType(.password)
                        .padding()
                        .background(.quaternary, in: RoundedRectangle(cornerRadius: 10))
                }

                if let error = errorMessage {
                    Text(error)
                        .foregroundStyle(.red)
                        .font(.caption)
                }

                Button(action: login) {
                    Group {
                        if isLoading {
                            ProgressView()
                        } else {
                            Text("Log In")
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

                NavigationLink("Create account", destination: RegisterView())
                    .font(.subheadline)

                Spacer()
            }
            .padding(.horizontal, 32)
        }
    }

    private func login() {
        isLoading = true
        errorMessage = nil

        Task {
            defer { isLoading = false }
            do {
                var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/auth/login"))
                req.httpMethod = "POST"
                req.setValue("application/json", forHTTPHeaderField: "Content-Type")
                req.httpBody = try JSONSerialization.data(withJSONObject: [
                    "email": email,
                    "password": password,
                ])

                let (data, resp) = try await URLSession.shared.data(for: req)
                guard let http = resp as? HTTPURLResponse else { return }

                if http.statusCode == 401 {
                    errorMessage = "Incorrect email or password"
                    return
                }
                guard http.statusCode == 200 else {
                    errorMessage = "Login failed (\(http.statusCode))"
                    return
                }

                let body = try JSONDecoder().decode(LoginResponse.self, from: data)
                await MainActor.run {
                    session.store(
                        accessToken: body.accessToken,
                        refreshToken: body.refreshToken ?? ""
                    )
                }
            } catch {
                errorMessage = error.localizedDescription
            }
        }
    }
}

private struct LoginResponse: Decodable {
    let accessToken: String
    let refreshToken: String?
    enum CodingKeys: String, CodingKey {
        case accessToken = "access_token"
        case refreshToken = "refresh_token"
    }
}
