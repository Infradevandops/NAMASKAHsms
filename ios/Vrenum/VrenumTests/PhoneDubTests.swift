import XCTest
@testable import Vrenum

final class PhoneDubTests: XCTestCase {

    private var jobID: String!
    private var dub: PhoneDub!

    override func setUp() {
        super.setUp()
        jobID = "test-job-\(UUID().uuidString)"
        dub = PhoneDub(jobID: jobID)
    }

    override func tearDown() {
        dub.purge()
        super.tearDown()
    }

    func testNewJobHasZeroCompleted() {
        XCTAssertEqual(dub.completedCount(), 0)
    }

    func testRunCompletesAllSegments() async {
        let segments = (0..<5).map {
            PhoneDub.Segment(id: "seg-\($0)", index: $0, payload: Data())
        }

        await dub.run(segments: segments) { _ in
            // no-op work — succeeds immediately
        }

        XCTAssertEqual(dub.completedCount(), 5)
        XCTAssertTrue(dub.failedSegmentIDs().isEmpty)
    }

    func testRunMarksFailedOnThrow() async {
        let segments = [PhoneDub.Segment(id: "fail-seg", index: 0, payload: Data())]

        await dub.run(segments: segments) { _ in
            throw URLError(.badServerResponse)
        }

        XCTAssertEqual(dub.completedCount(), 0)
        XCTAssertEqual(dub.failedSegmentIDs(), ["fail-seg"])
    }

    func testRunSkipsAlreadyCompletedSegments() async {
        let segments = (0..<3).map {
            PhoneDub.Segment(id: "seg-\($0)", index: $0, payload: Data())
        }

        // First run — complete all
        await dub.run(segments: segments) { _ in }
        XCTAssertEqual(dub.completedCount(), 3)

        var secondRunCount = 0
        // Second run — all should be skipped
        await dub.run(segments: segments) { _ in
            secondRunCount += 1
        }

        XCTAssertEqual(secondRunCount, 0, "Completed segments must be skipped on resume")
    }

    func testCheckpointPersistsAcrossInstances() async {
        let segments = [PhoneDub.Segment(id: "persist-seg", index: 0, payload: Data())]
        await dub.run(segments: segments) { _ in }

        // New instance with same jobID reads from disk
        let dub2 = PhoneDub(jobID: jobID)
        XCTAssertEqual(dub2.state(for: "persist-seg"), .completed)
        dub2.purge()
    }

    func testPurgeClearsCheckpoints() async {
        let segments = [PhoneDub.Segment(id: "purge-seg", index: 0, payload: Data())]
        await dub.run(segments: segments) { _ in }
        dub.purge()

        let dub2 = PhoneDub(jobID: jobID)
        XCTAssertEqual(dub2.state(for: "purge-seg"), .pending)
    }

    func testConcurrencyThrottleDoesNotExceedLimit() async {
        let concurrency = 2
        var peakInFlight = 0
        var currentInFlight = 0
        let lock = NSLock()

        let segments = (0..<10).map {
            PhoneDub.Segment(id: "c-\($0)", index: $0, payload: Data())
        }

        await dub.run(segments: segments, concurrency: concurrency) { _ in
            lock.withLock {
                currentInFlight += 1
                peakInFlight = max(peakInFlight, currentInFlight)
            }
            try await Task.sleep(nanoseconds: 1_000_000) // 1ms
            lock.withLock { currentInFlight -= 1 }
        }

        XCTAssertLessThanOrEqual(peakInFlight, concurrency)
    }
}
