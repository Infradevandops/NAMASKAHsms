import SwiftUI
import AuthenticationServices

struct GoogleOAuthView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        VStack(spacing: 16) {
            Text("Sign in with Google")
                .font(.headline)

            Button(action: startGoogleOAuth) {
                HStack {
                    Image(systemName: "globe")
                    Text("Continue with Google")
                }
                .frame(maxWidth: .infinity)
                .padding()
                .background(Color.blue)
                .foregroundColor(.white)
                .cornerRadius(8)
            }
            .disabled(isLoading)

            if let error = errorMessage {
                Text(error)
                    .foregroundColor(.red)
                    .font(.caption)
            }

            if isLoading {
                ProgressView()
            }
        }
        .padding()
    }

    private func startGoogleOAuth() {
        isLoading = true
        errorMessage = nil

        let callbackURL = URL(string: "app.vrenum.ios://oauth/callback")!
        let authURL = URL(string: "https://vrenum.app/api/auth/google/authorize?redirect_uri=\(callbackURL.absoluteString)")!

        let session = ASWebAuthenticationSession(url: authURL, callbackURLScheme: "app.vrenum.ios") { callbackURL, error in
            DispatchQueue.main.async {
                isLoading = false

                if let error = error {
                    errorMessage = "OAuth failed: \(error.localizedDescription)"
                    return
                }

                guard let callbackURL = callbackURL,
                      let components = URLComponents(url: callbackURL, resolvingAgainstBaseURL: true),
                      let code = components.queryItems?.first(where: { $0.name == "code" })?.value else {
                    errorMessage = "Invalid callback"
                    return
                }

                exchangeCodeForToken(code)
            }
        }

        session.presentationContextProvider = ASWebAuthenticationPresentationContextProvider { _ in
            return ASPresentationAnchor()
        }

        session.start()
    }

    private func exchangeCodeForToken(_ code: String) {
        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/auth/google/callback",
                    body: ["code": code]
                )
                let token = try JSONDecoder().decode(TokenBody.self, from: response)
                sessionStore.setToken(token.accessToken, refreshToken: token.refreshToken)
            } catch {
                DispatchQueue.main.async {
                    errorMessage = "Token exchange failed: \(error.localizedDescription)"
                }
            }
        }
    }
}

struct TokenBody: Decodable {
    let accessToken: String
    let refreshToken: String?

    enum CodingKeys: String, CodingKey {
        case accessToken = "access_token"
        case refreshToken = "refresh_token"
    }
}
