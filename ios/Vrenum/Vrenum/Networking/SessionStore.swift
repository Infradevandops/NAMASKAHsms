import Foundation
import Security

/// Persists access + refresh tokens in Keychain.
/// Intercepts 401s and silently re-exchanges the refresh token before retrying.
@MainActor
final class SessionStore: ObservableObject {

    @Published private(set) var accessToken: String?
    @Published private(set) var isAuthenticated: Bool = false
    @Published private(set) var isLoading: Bool = true   // true until Keychain read completes
    @Published private(set) var currentUser: UserProfile?

    private let service = "app.vrenum"
    private let accessKey = "access_token"
    private let refreshKey = "refresh_token"

    private let baseURL: URL
    private var refreshTask: Task<String, Error>?   // coalesces concurrent 401s
    private let urlSession: URLSession

    init(baseURL: URL, urlSession: URLSession = .shared) {
        self.baseURL = baseURL
        self.urlSession = urlSession
        accessToken = read(key: accessKey)
        isAuthenticated = accessToken != nil
        isLoading = false
    }

    // MARK: - Store / clear

    func store(accessToken: String, refreshToken: String) {
        write(key: accessKey, value: accessToken)
        write(key: refreshKey, value: refreshToken)
        self.accessToken = accessToken
        isAuthenticated = true
        Task { await fetchMe() }
    }

    func clear() {
        delete(key: accessKey)
        delete(key: refreshKey)
        accessToken = nil
        isAuthenticated = false
        currentUser = nil
    }

    // MARK: - User prefetch

    func fetchMe() async {
        guard isAuthenticated else { return }
        do {
            var req = URLRequest(url: baseURL.appendingPathComponent("api/auth/me"))
            req.httpMethod = "GET"
            let (data, resp) = try await perform(req)
            if resp.statusCode == 200 {
                currentUser = try? JSONDecoder().decode(UserProfile.self, from: data)
            }
        } catch {
            // non-fatal — UI falls back to showing email from token
        }
    }

    // MARK: - Authenticated request with auto-refresh

    /// Performs `request`, transparently re-exchanges on 401 and retries once.
    func perform(_ request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        let (data, resp) = try await fire(request, token: accessToken)

        if resp.statusCode != 401 {
            return (data, resp)
        }

        // 401 — refresh and retry
        let fresh = try await refreshAccessToken()
        var retried = request
        retried.setValue("Bearer \(fresh)", forHTTPHeaderField: "Authorization")
        let (data2, resp2) = try await fire(retried, token: fresh)
        return (data2, resp2)
    }

    // MARK: - Token refresh (coalesced)

    func refreshAccessToken() async throws -> String {
        // If a refresh is already in flight, wait for it instead of double-firing
        if let existing = refreshTask {
            return try await existing.value
        }

        let task = Task<String, Error> { [weak self] in
            guard let self else { throw URLError(.cancelled) }
            return try await self.exchangeRefreshToken()
        }
        refreshTask = task
        defer { refreshTask = nil }

        let token = try await task.value
        return token
    }

    // MARK: - Private

    private func exchangeRefreshToken() async throws -> String {
        guard let refresh = read(key: refreshKey) else {
            clear()
            throw SessionError.noRefreshToken
        }

        var req = URLRequest(url: baseURL.appendingPathComponent("api/auth/token/refresh"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: ["refresh_token": refresh])

        let (data, resp) = try await urlSession.data(for: req)

        guard let http = resp as? HTTPURLResponse else { throw URLError(.badServerResponse) }

        if http.statusCode == 401 {
            clear()
            NotificationCenter.default.post(name: .sessionExpired, object: nil)
            throw SessionError.sessionExpired
        }

        guard http.statusCode == 200 else { throw URLError(.badServerResponse) }

        let body = try JSONDecoder().decode(TokenBody.self, from: data)
        store(accessToken: body.accessToken, refreshToken: body.refreshToken ?? refresh)
        return body.accessToken
    }

    private func fire(_ request: URLRequest, token: String?) async throws -> (Data, HTTPURLResponse) {
        var req = request
        if let token {
            req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        let (data, resp) = try await urlSession.data(for: req)
        guard let http = resp as? HTTPURLResponse else { throw URLError(.badServerResponse) }
        return (data, http)
    }

    // MARK: - Keychain helpers

    private func write(key: String, value: String) {
        let data = Data(value.utf8)
        let query: [CFString: Any] = [
            kSecClass: kSecClassGenericPassword,
            kSecAttrService: service,
            kSecAttrAccount: key,
        ]
        var attrs: [CFString: Any] = query
        attrs[kSecValueData] = data
        attrs[kSecAttrAccessible] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly

        if SecItemCopyMatching(query as CFDictionary, nil) == errSecSuccess {
            SecItemUpdate(query as CFDictionary, [kSecValueData: data] as CFDictionary)
        } else {
            SecItemAdd(attrs as CFDictionary, nil)
        }
    }

    private func read(key: String) -> String? {
        let query: [CFString: Any] = [
            kSecClass: kSecClassGenericPassword,
            kSecAttrService: service,
            kSecAttrAccount: key,
            kSecReturnData: true,
            kSecMatchLimit: kSecMatchLimitOne,
        ]
        var result: AnyObject?
        guard SecItemCopyMatching(query as CFDictionary, &result) == errSecSuccess,
              let data = result as? Data
        else { return nil }
        return String(data: data, encoding: .utf8)
    }

    private func delete(key: String) {
        let query: [CFString: Any] = [
            kSecClass: kSecClassGenericPassword,
            kSecAttrService: service,
            kSecAttrAccount: key,
        ]
        SecItemDelete(query as CFDictionary)
    }
}

// MARK: - Supporting types

private struct TokenBody: Decodable {
    let accessToken: String
    let refreshToken: String?
    enum CodingKeys: String, CodingKey {
        case accessToken = "access_token"
        case refreshToken = "refresh_token"
    }
}

enum SessionError: Error {
    case noRefreshToken
    case sessionExpired
}

struct UserProfile: Decodable {
    let id: String
    let email: String
    let username: String?
    let subscriptionTier: String?
    let credits: Double?
    enum CodingKeys: String, CodingKey {
        case id, email, username, credits
        case subscriptionTier = "subscription_tier"
    }
}

extension Notification.Name {
    static let sessionExpired = Notification.Name("SessionExpired")
}
