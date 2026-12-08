import Foundation

/// Processes a multi-segment job (e.g. voice dub, bulk verification).
/// Each segment is checkpointed to disk on completion so a crash/kill
/// resumes from the last successful segment, never re-doing work.
final class PhoneDub {

    // MARK: - Types

    struct Segment: Codable, Identifiable {
        let id: String
        let index: Int
        let payload: Data
    }

    enum SegmentState: String, Codable {
        case pending, completed, failed
    }

    // MARK: - Public

    let jobID: String

    // MARK: - Private

    private let checkpointURL: URL
    private var checkpoints: [String: SegmentState] = [:]   // segmentID → state
    private let lock = NSLock()

    init(jobID: String) {
        self.jobID = jobID
        let dir = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phonedub_checkpoints", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        checkpointURL = dir.appendingPathComponent("\(jobID).json")
        checkpoints = loadCheckpoints()
    }

    // MARK: - Run

    /// Processes `segments` concurrently, skipping any already checkpointed as `.completed`.
    /// `work` is your per-segment async closure; throw to mark the segment `.failed`.
    func run(
        segments: [Segment],
        concurrency: Int = 3,
        work: @escaping (Segment) async throws -> Void
    ) async {
        await withTaskGroup(of: Void.self) { group in
            var inFlight = 0

            for segment in segments {
                // Skip already-done segments
                if state(for: segment.id) == .completed { continue }

                // Throttle concurrency
                if inFlight >= concurrency {
                    await group.next()
                    inFlight -= 1
                }

                group.addTask { [weak self] in
                    guard let self else { return }
                    do {
                        try await work(segment)
                        self.checkpoint(segment.id, state: .completed)
                    } catch {
                        self.checkpoint(segment.id, state: .failed)
                    }
                }
                inFlight += 1
            }

            await group.waitForAll()
        }
    }

    // MARK: - Checkpoint helpers

    func state(for segmentID: String) -> SegmentState {
        lock.withLock { checkpoints[segmentID] ?? .pending }
    }

    func completedCount() -> Int {
        lock.withLock { checkpoints.values.filter { $0 == .completed }.count }
    }

    func failedSegmentIDs() -> [String] {
        lock.withLock { checkpoints.filter { $0.value == .failed }.map(\.key) }
    }

    /// Clears all checkpoints for this job (call after confirmed server-side completion).
    func purge() {
        lock.withLock { checkpoints = [:] }
        try? FileManager.default.removeItem(at: checkpointURL)
    }

    // MARK: - Persistence

    private func checkpoint(_ id: String, state: SegmentState) {
        lock.withLock { checkpoints[id] = state }
        saveCheckpoints()
    }

    private func saveCheckpoints() {
        let snapshot = lock.withLock { checkpoints }
        guard let data = try? JSONEncoder().encode(snapshot) else { return }
        try? data.write(to: checkpointURL, options: .atomic)
    }

    private func loadCheckpoints() -> [String: SegmentState] {
        guard
            let data = try? Data(contentsOf: checkpointURL),
            let decoded = try? JSONDecoder().decode([String: SegmentState].self, from: data)
        else { return [:] }
        return decoded
    }
}
