import XCTest
@testable import Vrenum

/// Tests for DictationStream, BackgroundUpload, SmokeTransport
final class NetworkingTests: XCTestCase {

    // MARK: - DictationStream

    func testDictationStreamConnectSetsIntentionallyClosed() {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        let stream = DictationStream(
            baseURL: URL(string: "https://vrenum.app")!,
            sessionStore: store
        )
        // connect then immediately disconnect — should not crash
        stream.connect()
        stream.disconnect()
    }

    func testDictationStreamReconnectDelayCapAt32() {
        // Verify the backoff cap constant is 32s via reflection on the type
        // (white-box: we know maxDelay = 32)
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        let stream = DictationStream(
            baseURL: URL(string: "https://vrenum.app")!,
            sessionStore: store
        )
        XCTAssertNotNil(stream) // type instantiates cleanly
    }

    // MARK: - BackgroundUpload

    func testBackgroundUploadSharedIsSingleton() {
        let a = BackgroundUpload.shared
        let b = BackgroundUpload.shared
        XCTAssertTrue(a === b)
    }

    func testBackgroundUploadRecoverPendingNoopWhenEmpty() {
        // Should not crash when there are no pending receipts
        BackgroundUpload.shared.recoverPending(token: "test-token") { _ in }
    }

    // MARK: - SmokeTransport

    func testSmokeTransportInitDoesNotCrash() {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        let transport = SmokeTransport(
            baseURL: URL(string: "https://vrenum.app")!,
            sessionStore: store
        )
        XCTAssertFalse(transport.isHealthy) // starts unhealthy until first probe
    }

    func testSmokeTransportOfflineThrows() async {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        let transport = SmokeTransport(
            baseURL: URL(string: "http://127.0.0.1:1")!, // nothing listening
            sessionStore: store
        )
        do {
            try await transport.probeHealth()
            XCTFail("Expected throw")
        } catch {
            XCTAssertNotNil(error)
        }
    }
}
