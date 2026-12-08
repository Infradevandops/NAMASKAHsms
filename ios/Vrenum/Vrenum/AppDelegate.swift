import UIKit

final class AppDelegate: NSObject, UIApplicationDelegate {

    /// Injected by VrenumApp after StateObject is ready
    var session: SessionStore?

    // Background URLSession completion handler — iOS calls this after app relaunch
    // to hand back a background session that finished while the app was killed.
    private var backgroundCompletionHandlers: [String: () -> Void] = [:]

    func application(
        _ application: UIApplication,
        handleEventsForBackgroundURLSession identifier: String,
        completionHandler: @escaping () -> Void
    ) {
        backgroundCompletionHandlers[identifier] = completionHandler

        // Listen for BackgroundUpload to signal it's done processing the session
        NotificationCenter.default.addObserver(
            forName: .backgroundUploadSessionFinished,
            object: nil,
            queue: .main
        ) { [weak self] note in
            guard let id = note.object as? String,
                  let handler = self?.backgroundCompletionHandlers.removeValue(forKey: id)
            else { return }
            handler()
        }
    }

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        // Recover any uploads that were interrupted by a kill/crash
        Task { @MainActor in
            guard let token = session?.accessToken else { return }
            BackgroundUpload.shared.recoverPending(token: token) { _ in }
        }
        return true
    }
}
