import SwiftUI

@main
struct VrenumApp: App {

    @UIApplicationDelegateAdaptor(AppDelegate.self) var appDelegate

    @StateObject private var session = SessionStore(baseURL: Config.baseURL)

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(session)
                .onAppear {
                    appDelegate.session = session
                }
        }
    }
}
