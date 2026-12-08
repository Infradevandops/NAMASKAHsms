import SwiftUI
import AuthenticationServices

struct GoogleOAuthView: View {
    @EnvironmentObject var session: SessionStore
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        VStack(spacing: 16) {
            Button(action: { Task { await loginWithGoogle() } }) {
                HStack {
                    Image(systemName: "globe")
                    Text("Sign in with Google")
                        .fontWeight(.semibold)
                }
                .frame(maxWidth: .infinity)
                .padding()
                .background(Color.blue)
                .foregroundStyle(.white)
                .clipShape(RoundedRectangle(cornerRadius: 10))
            }
            .disabled(isLoading)

            if let error = errorMessage {
                Text(error).foregroundStyle(.red).font(.caption)
            }
        }
    }

    private func loginWithGoogle() async {
        isLoading = true
        defer { isLoading = false }

        do {
            let session = ASWebAuthenticationSession(
                url: URL(string: "https://accounts.google.com/o/oauth2/v2/auth?client_id=YOUR_CLIENT_ID&redirect_uri=app.vrenum.ios://oauth/callback&response_type=code&scope=email")!,
                callbackURLScheme: "app.vrenum.ios"
            ) { url, error in
                if let url = url, let code = URLComponents(url: url, resolvingAgainstBaseURL: true)?.queryItems?.first(where: { $0.name == "code" })?.value {
                    Task { await exchangeCode(code) }
                }
            }
            session.presentationContextProvider = self
            session.start()
        }
    }

    private func exchangeCode(_ code: String) async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/auth/google"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: ["code": code])

            let (data, resp) = try await URLSession.shared.data(for: req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(LoginResponse.self, from: data)
                await MainActor.run {
                    session.store(accessToken: body.accessToken, refreshToken: body.refreshToken ?? "")
                }
            }
        } catch {
            await MainActor.run { errorMessage = error.localizedDescription }
        }
    }
}

extension GoogleOAuthView: ASWebAuthenticationPresentationContextProviding {
    func presentationAnchor(for session: ASWebAuthenticationSession) -> ASPresentationAnchor {
        ASPresentationAnchor()
    }
}

struct LoginResponse: Decodable {
    let accessToken: String
    let refreshToken: String?
    enum CodingKeys: String, CodingKey {
        case accessToken = "access_token"
        case refreshToken = "refresh_token"
    }
}
