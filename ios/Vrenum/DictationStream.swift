import Foundation
import Combine

/// Real-time WebSocket stream for notifications.
/// - Keepalive: ping every 25 s, expects "pong" back.
/// - On reconnect: fetches missed notifications via REST so nothing is lost.
final class DictationStream: NSObject {

    // MARK: - Public

    /// Emits decoded server messages.
    let messages = PassthroughSubject<ServerMessage, Never>()

    // MARK: - Private

    private let session: URLSession
    private let baseURL: URL
    private var socket: URLSessionWebSocketTask?
    private var pingTimer: Timer?
    private var reconnectTask: Task<Void, Never>?
    private var reconnectDelay: TimeInterval = 1
    private let maxDelay: TimeInterval = 32
    private var isIntentionallyClosed = false

    private weak var sessionStore: SessionStore?

    init(baseURL: URL, sessionStore: SessionStore) {
        self.baseURL = baseURL
        self.sessionStore = sessionStore
        self.session = URLSession(configuration: .default)
        super.init()
    }

    func connect() {
        isIntentionallyClosed = false
        openSocket()
    }

    func disconnect() {
        isIntentionallyClosed = true
        teardown()
    }

    // MARK: - Socket lifecycle

    private func openSocket() {
        guard let token = sessionStore?.accessToken else { return }

        var req = URLRequest(url: baseURL.appendingPathComponent("ws/notifications"))
        req.timeoutInterval = 10
        socket = session.webSocketTask(with: req)
        socket?.resume()

        // Auth handshake — token in first message, never in URL
        send(["type": "auth", "token": token])
        scheduleReceive()
        startPing()
    }

    private func teardown() {
        pingTimer?.invalidate()
        pingTimer = nil
        socket?.cancel(with: .normalClosure, reason: nil)
        socket = nil
    }

    // MARK: - Receive loop

    private func scheduleReceive() {
        socket?.receive { [weak self] result in
            guard let self else { return }
            switch result {
            case .success(let msg):
                self.handle(msg)
                self.scheduleReceive()          // re-arm
            case .failure:
                self.teardown()
                self.scheduleReconnect()
            }
        }
    }

    private func handle(_ msg: URLSessionWebSocketTask.Message) {
        guard case .string(let text) = msg else { return }
        if text == "pong" { return }

        guard
            let data = text.data(using: .utf8),
            let decoded = try? JSONDecoder().decode(ServerMessage.self, from: data)
        else { return }

        messages.send(decoded)
    }

    // MARK: - Keepalive

    private func startPing() {
        pingTimer?.invalidate()
        pingTimer = Timer.scheduledTimer(withTimeInterval: 25, repeats: true) { [weak self] _ in
            self?.socket?.send(.string("ping")) { _ in }
        }
    }

    // MARK: - Reconnect with ticket refresh

    private func scheduleReconnect() {
        guard !isIntentionallyClosed else { return }

        reconnectTask?.cancel()
        let delay = reconnectDelay
        reconnectDelay = min(reconnectDelay * 2, maxDelay)

        reconnectTask = Task {
            try? await Task.sleep(nanoseconds: UInt64(delay * 1_000_000_000))
            guard !Task.isCancelled, !self.isIntentionallyClosed else { return }

            // Refresh missed tickets/notifications before re-opening socket
            await self.fetchMissedNotifications()
            self.openSocket()
        }
    }

    /// Pulls any notifications that arrived while the socket was down.
    private func fetchMissedNotifications() async {
        guard
            let token = sessionStore?.accessToken,
            let url = URL(string: "\(baseURL)api/notifications")
        else { return }

        var req = URLRequest(url: url)
        req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        req.cachePolicy = .reloadIgnoringLocalCacheData

        guard
            let (data, _) = try? await URLSession.shared.data(for: req),
            let envelope = try? JSONDecoder().decode(NotificationEnvelope.self, from: data)
        else { return }

        for n in envelope.notifications where !n.isRead {
            messages.send(ServerMessage(type: "notification", data: n.asDict))
        }

        // Reset backoff only after a successful fetch (proves server is reachable)
        reconnectDelay = 1
    }

    // MARK: - Helpers

    private func send(_ dict: [String: String]) {
        guard
            let data = try? JSONSerialization.data(withJSONObject: dict),
            let text = String(data: data, encoding: .utf8)
        else { return }
        socket?.send(.string(text)) { _ in }
    }
}

// MARK: - Supporting types

struct ServerMessage: Decodable {
    let type: String
    let data: [String: String]?

    init(type: String, data: [String: String]?) {
        self.type = type
        self.data = data
    }
}

private struct NotificationEnvelope: Decodable {
    let notifications: [RemoteNotification]
}

private struct RemoteNotification: Decodable {
    let id: String
    let title: String
    let message: String?
    let type: String
    let isRead: Bool

    var asDict: [String: String] {
        ["id": id, "title": title, "message": message ?? "", "type": type]
    }

    enum CodingKeys: String, CodingKey {
        case id, title, message, type
        case isRead = "is_read"
    }
}
