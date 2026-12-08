import XCTest
@testable import Vrenum

final class SupportDisputesTests: XCTestCase {

    func testTicketsListLoads() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/support/tickets")!)
        req.httpMethod = "GET"

        let (data, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 200)

        let body = try JSONDecoder().decode(TicketsResponse.self, from: data)
        XCTAssertIsNotNil(body.tickets)
    }

    func testCreateTicketSucceeds() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/support/tickets")!)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: [
            "subject": "Test Subject",
            "message": "Test Message",
        ])

        let (_, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 201)
    }

    func testTicketDetailLoads() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/support/tickets/test-id")!)
        req.httpMethod = "GET"

        let (data, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 200)

        let body = try JSONDecoder().decode(TicketDetailResponse.self, from: data)
        XCTAssertIsNotNil(body.replies)
    }

    func testReplyToTicketSucceeds() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/support/tickets/test-id/reply")!)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: ["message": "Test Reply"])

        let (_, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 201)
    }

    func testDisputesListLoads() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/disputes")!)
        req.httpMethod = "GET"

        let (data, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 200)

        let body = try JSONDecoder().decode(DisputesResponse.self, from: data)
        XCTAssertIsNotNil(body.disputes)
    }

    func testCreateDisputeSucceeds() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/disputes")!)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: [
            "service": "google",
            "reason": "Test reason",
        ])

        let (_, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 201)
    }

    func testEvidenceUploadSucceeds() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/disputes/test-id/evidence")!)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: ["file": "base64-encoded-data"])

        let (_, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 201)
    }

    func testKYCDocumentUploadSucceeds() async throws {
        let store = SessionStore(baseURL: URL(string: "https://vrenum.app")!)
        store.store(accessToken: "test-token", refreshToken: "test-refresh")

        var req = URLRequest(url: URL(string: "https://vrenum.app/api/kyc/upload")!)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: [
            "document_type": "passport",
            "image_data": "base64-encoded-data",
        ])

        let (_, resp) = try await store.perform(req)
        XCTAssertEqual(resp.statusCode, 201)
    }
}
