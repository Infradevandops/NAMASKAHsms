import Foundation

/// Durable background uploads using URLSession background transfer.
/// Receipts are journalled to disk before the upload starts, so a kill/crash
/// can be recovered on next launch by calling `recoverPending()`.
final class BackgroundUpload: NSObject {

    // MARK: - Public

    static let shared = BackgroundUpload()

    typealias Completion = (Result<Data, Error>) -> Void

    // MARK: - Private

    private let sessionID = "app.vrenum.background-upload"
    private lazy var bgSession: URLSession = {
        let cfg = URLSessionConfiguration.background(withIdentifier: sessionID)
        cfg.isDiscretionary = false
        cfg.sessionSendsLaunchEvents = true
        return URLSession(configuration: cfg, delegate: self, delegateQueue: nil)
    }()

    private let journalURL: URL = {
        let dir = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("upload_receipts", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir
    }()

    private var completions: [Int: Completion] = [:]   // taskID → handler
    private let lock = NSLock()

    // MARK: - Upload

    /// Enqueues a durable upload. Receipt is written to disk first.
    @discardableResult
    func upload(
        data: Data,
        to url: URL,
        token: String,
        metadata: [String: String] = [:],
        completion: @escaping Completion
    ) -> URLSessionUploadTask {
        let receipt = Receipt(url: url.absoluteString, token: token, metadata: metadata)
        persist(receipt)

        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        req.setValue("application/octet-stream", forHTTPHeaderField: "Content-Type")

        // Write body to a temp file — required for background uploads
        let tmp = FileManager.default.temporaryDirectory
            .appendingPathComponent(receipt.id + ".bin")
        try? data.write(to: tmp)

        let task = bgSession.uploadTask(with: req, fromFile: tmp)
        lock.withLock { completions[task.taskIdentifier] = completion }
        task.resume()
        return task
    }

    // MARK: - Recovery on launch

    /// Call from AppDelegate/Scene after launch to retry any interrupted uploads.
    func recoverPending(token: String, completion: @escaping Completion) {
        let receipts = loadAllReceipts()
        guard !receipts.isEmpty else { return }

        bgSession.getAllTasks { [weak self] tasks in
            guard let self else { return }
            let activeTmpFiles = Set(tasks.compactMap { ($0 as? URLSessionUploadTask)?.originalRequest?.url?.absoluteString })

            for receipt in receipts {
                guard !activeTmpFiles.contains(receipt.url) else { continue }

                let tmp = FileManager.default.temporaryDirectory
                    .appendingPathComponent(receipt.id + ".bin")
                guard FileManager.default.fileExists(atPath: tmp.path),
                      let url = URL(string: receipt.url)
                else {
                    self.removeReceipt(id: receipt.id)
                    continue
                }

                var req = URLRequest(url: url)
                req.httpMethod = "POST"
                req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
                req.setValue("application/octet-stream", forHTTPHeaderField: "Content-Type")

                let task = self.bgSession.uploadTask(with: req, fromFile: tmp)
                self.lock.withLock { self.completions[task.taskIdentifier] = completion }
                task.resume()
            }
        }
    }

    // MARK: - Receipt journal

    private func persist(_ receipt: Receipt) {
        guard let data = try? JSONEncoder().encode(receipt) else { return }
        try? data.write(to: journalURL.appendingPathComponent(receipt.id + ".json"))
    }

    private func removeReceipt(id: String) {
        try? FileManager.default.removeItem(at: journalURL.appendingPathComponent(id + ".json"))
    }

    private func loadAllReceipts() -> [Receipt] {
        let files = (try? FileManager.default.contentsOfDirectory(at: journalURL, includingPropertiesForKeys: nil)) ?? []
        return files.compactMap { url in
            guard let data = try? Data(contentsOf: url) else { return nil }
            return try? JSONDecoder().decode(Receipt.self, from: data)
        }
    }
}

// MARK: - URLSessionDelegate

extension BackgroundUpload: URLSessionDataDelegate {

    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        lock.withLock {
            if let cb = completions[dataTask.taskIdentifier] {
                completions.removeValue(forKey: dataTask.taskIdentifier)
                cb(.success(data))
            }
        }
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        guard let error else { return }
        lock.withLock {
            if let cb = completions[task.taskIdentifier] {
                completions.removeValue(forKey: task.taskIdentifier)
                cb(.failure(error))
            }
        }
    }

    /// System calls this after app relaunch to hand back background session.
    func urlSessionDidFinishEvents(forBackgroundURLSession session: URLSession) {
        DispatchQueue.main.async {
            // Notify AppDelegate to call completionHandler if stored
            NotificationCenter.default.post(name: .backgroundUploadSessionFinished, object: session.configuration.identifier)
        }
    }
}

// MARK: - Supporting types

private struct Receipt: Codable {
    let id: String
    let url: String
    let token: String
    let metadata: [String: String]
    let createdAt: Date

    init(url: String, token: String, metadata: [String: String]) {
        self.id = UUID().uuidString
        self.url = url
        self.token = token
        self.metadata = metadata
        self.createdAt = Date()
    }
}

extension Notification.Name {
    static let backgroundUploadSessionFinished = Notification.Name("BackgroundUploadSessionFinished")
}
