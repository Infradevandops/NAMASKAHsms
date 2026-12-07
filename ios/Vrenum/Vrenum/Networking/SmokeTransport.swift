import Foundation
import Network

/// Lightweight transport layer that:
/// 1. Probes `/api/health` before every request.
/// 2. Re-probes automatically on every network path change (WiFi ↔ Cell ↔ offline).
/// 3. Never silently drops a request — throws `SmokeError.unhealthy` if the probe fails.
final class SmokeTransport {

    // MARK: - Public

    enum SmokeError: Error {
        case unhealthy(String)
        case offline
    }

    @Published private(set) var isHealthy: Bool = false

    // MARK: - Private

    private let baseURL: URL
    private weak var sessionStore: SessionStore?
    private let monitor = NWPathMonitor()
    private let monitorQueue = DispatchQueue(label: "app.vrenum.smoke.monitor")
    private var lastPath: NWPath?

    init(baseURL: URL, sessionStore: SessionStore) {
        self.baseURL = baseURL
        self.sessionStore = sessionStore
        startMonitor()
    }

    deinit { monitor.cancel() }

    // MARK: - Request

    /// Performs a health-gated authenticated request.
    func request(_ urlRequest: URLRequest) async throws -> (Data, HTTPURLResponse) {
        try await probeHealth()

        guard let store = sessionStore else { throw SmokeError.unhealthy("No session") }
        return try await store.perform(urlRequest)
    }

    // MARK: - Health probe

    @discardableResult
    func probeHealth() async throws -> Bool {
        guard let path = monitor.currentPath as NWPath?,
              path.status == .satisfied
        else {
            isHealthy = false
            throw SmokeError.offline
        }

        let url = baseURL.appendingPathComponent("api/health")
        var req = URLRequest(url: url)
        req.timeoutInterval = 5
        req.cachePolicy = .reloadIgnoringLocalAndRemoteCacheData

        do {
            let (_, resp) = try await URLSession.shared.data(for: req)
            let ok = (resp as? HTTPURLResponse)?.statusCode == 200
            await MainActor.run { isHealthy = ok }
            if !ok { throw SmokeError.unhealthy("Health endpoint returned non-200") }
            return true
        } catch let e as SmokeError {
            throw e
        } catch {
            await MainActor.run { isHealthy = false }
            throw SmokeError.unhealthy(error.localizedDescription)
        }
    }

    // MARK: - Network monitor

    private func startMonitor() {
        monitor.pathUpdateHandler = { [weak self] path in
            guard let self else { return }

            let wasOffline = self.lastPath?.status != .satisfied
            let nowOnline  = path.status == .satisfied
            self.lastPath  = path

            // Re-probe whenever the path changes (interface switch or recovery)
            if nowOnline {
                Task {
                    try? await self.probeHealth()
                    if wasOffline {
                        // Notify observers that connectivity was restored
                        await MainActor.run {
                            NotificationCenter.default.post(name: .smokeTransportReachable, object: nil)
                        }
                    }
                }
            } else {
                Task { await MainActor.run { self.isHealthy = false } }
            }
        }
        monitor.start(queue: monitorQueue)
    }
}

extension Notification.Name {
    static let smokeTransportReachable = Notification.Name("SmokeTransportReachable")
}
