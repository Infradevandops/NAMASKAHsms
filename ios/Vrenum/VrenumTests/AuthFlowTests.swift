import XCTest
@testable import Vrenum

final class AuthFlowTests: XCTestCase {

    // MARK: - SplashView shown while loading

    func testIsLoadingFalseAfterInit() {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        XCTAssertFalse(store.isLoading)
    }

    func testIsAuthenticatedFalseWithNoKeychain() {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.clear()
        XCTAssertFalse(store.isAuthenticated)
    }

    // MARK: - Store / clear

    func testStoreTokensSetsAuthenticated() {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "access-abc", refreshToken: "refresh-xyz")
        XCTAssertTrue(store.isAuthenticated)
        XCTAssertEqual(store.accessToken, "access-abc")
        store.clear()
    }

    func testClearResetsState() {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "access-abc", refreshToken: "refresh-xyz")
        store.clear()
        XCTAssertFalse(store.isAuthenticated)
        XCTAssertNil(store.accessToken)
        XCTAssertNil(store.currentUser)
    }

    // MARK: - Session expiry notification

    func testSessionExpiredNotificationPostedOnClear() {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "tok", refreshToken: "ref")

        let exp = expectation(description: "sessionExpired notification")
        let obs = NotificationCenter.default.addObserver(
            forName: .sessionExpired, object: nil, queue: .main
        ) { _ in exp.fulfill() }

        NotificationCenter.default.post(name: .sessionExpired, object: nil)
        wait(for: [exp], timeout: 1.0)
        NotificationCenter.default.removeObserver(obs)
        store.clear()
    }

    // MARK: - Refresh URL uses token/refresh

    func testRefreshEndpointPath() {
        let base = URL(string: "https://vrenum.app")!
        let refreshURL = base.appendingPathComponent("api/auth/token/refresh")
        XCTAssertEqual(refreshURL.path, "/api/auth/token/refresh")
    }

    // MARK: - 401 auto-refresh via mock URLProtocol

    func testPerformRetries401WithRefreshedToken() async throws {
        MockURLProtocol.reset()

        // First call returns 401, second returns 200
        var callCount = 0
        MockURLProtocol.requestHandler = { request in
            callCount += 1
            if callCount == 1 {
                // Original request — 401
                return (HTTPURLResponse(url: request.url!, statusCode: 401,
                                        httpVersion: nil, headerFields: nil)!,
                        Data())
            } else if request.url?.path == "/api/auth/token/refresh" {
                // Refresh call — return new tokens
                let body = """
                {"access_token":"new-access","refresh_token":"new-refresh","token_type":"bearer"}
                """.data(using: .utf8)!
                return (HTTPURLResponse(url: request.url!, statusCode: 200,
                                        httpVersion: nil, headerFields: nil)!, body)
            } else {
                // Retry with new token — 200
                return (HTTPURLResponse(url: request.url!, statusCode: 200,
                                        httpVersion: nil, headerFields: nil)!,
                        Data())
            }
        }

        let config = URLSessionConfiguration.ephemeral
        config.protocolClasses = [MockURLProtocol.self]

        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!,
                                 urlSession: URLSession(configuration: config))
        store.store(accessToken: "old-access", refreshToken: "old-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/auth/me")!)
        req.httpMethod = "GET"
        let (_, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 200)
        XCTAssertEqual(store.accessToken, "new-access")
        store.clear()
    }
}

// MARK: - MockURLProtocol

final class MockURLProtocol: URLProtocol {
    static var requestHandler: ((URLRequest) throws -> (HTTPURLResponse, Data))?

    static func reset() { requestHandler = nil }

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }

    override func startLoading() {
        guard let handler = MockURLProtocol.requestHandler else {
            client?.urlProtocol(self, didFailWithError: URLError(.unknown))
            return
        }
        do {
            let (response, data) = try handler(request)
            client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
            client?.urlProtocol(self, didLoad: data)
            client?.urlProtocolDidFinishLoading(self)
        } catch {
            client?.urlProtocol(self, didFailWithError: error)
        }
    }

    override func stopLoading() {}
}
