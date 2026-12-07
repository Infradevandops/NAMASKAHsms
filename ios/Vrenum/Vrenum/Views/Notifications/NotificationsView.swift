import SwiftUI

struct NotificationsView: View {
    @EnvironmentObject var session: SessionStore
    @State private var notifications: [Notification] = []
    @State private var isLoading = false

    var body: some View {
        NavigationStack {
            VStack {
                if isLoading {
                    ProgressView()
                } else if notifications.isEmpty {
                    Text("No notifications")
                        .foregroundStyle(.secondary)
                } else {
                    List(notifications, id: \.id) { notif in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(notif.title)
                                .font(.subheadline.bold())
                            Text(notif.message)
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                    }
                }
            }
            .navigationTitle("Notifications")
            .onAppear { Task { await loadNotifications() } }
        }
    }

    private func loadNotifications() async {
        isLoading = true
        defer { isLoading = false }

        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/notifications"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(NotificationsResponse.self, from: data)
                await MainActor.run { notifications = body.notifications }
            }
        } catch {}
    }
}

struct Notification: Decodable {
    let id: String
    let title: String
    let message: String
}

struct NotificationsResponse: Decodable {
    let notifications: [Notification]
}
