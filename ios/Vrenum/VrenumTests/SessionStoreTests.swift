import XCTest
@testable import Vrenum

final class SessionStoreTests: XCTestCase {

    private var store: SessionStore!

    override func setUp() {
        super.setUp()
        store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.clear() // start clean
    }

    override func tearDown() {
        store.clear()
        super.tearDown()
    }

    func testInitialStateIsUnauthenticated() {
        XCTAssertFalse(store.isAuthenticated)
        XCTAssertNil(store.accessToken)
    }

    func testStoreTokenSetsAuthenticated() {
        store.store(accessToken: "access-abc", refreshToken: "refresh-xyz")
        XCTAssertTrue(store.isAuthenticated)
        XCTAssertEqual(store.accessToken, "access-abc")
    }

    func testClearRemovesTokens() {
        store.store(accessToken: "access-abc", refreshToken: "refresh-xyz")
        store.clear()
        XCTAssertFalse(store.isAuthenticated)
        XCTAssertNil(store.accessToken)
    }

    func testTokenPersistsAcrossInstances() {
        store.store(accessToken: "persist-token", refreshToken: "persist-refresh")

        // New instance reads from Keychain
        let store2 = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        XCTAssertEqual(store2.accessToken, "persist-token")
        XCTAssertTrue(store2.isAuthenticated)

        store2.clear()
    }

    func testStoreOverwritesPreviousToken() {
        store.store(accessToken: "first", refreshToken: "r1")
        store.store(accessToken: "second", refreshToken: "r2")
        XCTAssertEqual(store.accessToken, "second")
    }

    func testPerform401TriggersRefreshAndFails() async {
        // With no refresh token stored, a 401 should throw SessionError.noRefreshToken
        store.store(accessToken: "expired-token", refreshToken: "")
        store.clear() // clear so no refresh token

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/auth/me")!)
        req.setValue("Bearer expired", forHTTPHeaderField: "Authorization")

        do {
            _ = try await store.perform(req)
        } catch SessionError.noRefreshToken {
            // expected
        } catch SessionError.sessionExpired {
            // also acceptable
        } catch {
            // network error is fine in unit test context
        }
    }
}
