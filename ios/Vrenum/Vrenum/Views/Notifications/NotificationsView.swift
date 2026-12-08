import SwiftUI

struct NotificationsView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var notifications: [Notification] = []
    @State private var isLoading = false

    struct Notification: Decodable, Identifiable {
        let id: String
        let title: String
        let message: String
        let type: String
        let read: Bool
        let createdAt: String

        enum CodingKeys: String, CodingKey {
            case id
            case title
            case message
            case type
            case read
            case createdAt = "created_at"
        }
    }

    var unreadCount: Int {
        notifications.filter { !$0.read }.count
    }

    var body: some View {
        NavigationView {
            VStack(spacing: 16) {
                if notifications.isEmpty {
                    VStack(spacing: 12) {
                        Image(systemName: "bell.slash")
                            .font(.system(size: 48))
                            .foregroundColor(.gray)
                        Text("No Notifications")
                            .font(.headline)
                        Text("You're all caught up!")
                            .font(.caption)
                            .foregroundColor(.gray)
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .center)
                } else {
                    List {
                        ForEach(notifications) { notification in
                            VStack(alignment: .leading, spacing: 8) {
                                HStack {
                                    VStack(alignment: .leading, spacing: 4) {
                                        Text(notification.title)
                                            .font(.subheadline)
                                            .fontWeight(notification.read ? .regular : .semibold)
                                        Text(notification.message)
                                            .font(.caption)
                                            .foregroundColor(.gray)
                                    }
                                    Spacer()
                                    if !notification.read {
                                        Circle()
                                            .fill(Color.blue)
                                            .frame(width: 8, height: 8)
                                    }
                                }
                                Text(notification.createdAt)
                                    .font(.caption2)
                                    .foregroundColor(.gray)
                            }
                            .contentShape(Rectangle())
                            .onTapGesture {
                                markAsRead(notification.id)
                            }
                        }
                    }
                }
            }
            .navigationTitle("Notifications")
            .toolbar {
                if unreadCount > 0 {
                    ToolbarItem(placement: .navigationBarTrailing) {
                        Button(action: markAllAsRead) {
                            Text("Mark All Read")
                                .font(.caption)
                        }
                    }
                }
            }
            .onAppear(perform: loadNotifications)
            .refreshable {
                await refreshNotifications()
            }
        }
    }

    private func loadNotifications() {
        isLoading = true
        Task {
            do {
                let response = try await sessionStore.transport.get("/api/notifications")
                let notifs = try JSONDecoder().decode([Notification].self, from: response)
                DispatchQueue.main.async {
                    notifications = notifs.sorted { $0.createdAt > $1.createdAt }
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func refreshNotifications() async {
        loadNotifications()
    }

    private func markAsRead(_ id: String) {
        Task {
            do {
                _ = try await sessionStore.transport.post("/api/notifications/\(id)/read", body: [:])
                DispatchQueue.main.async {
                    if let index = notifications.firstIndex(where: { $0.id == id }) {
                        notifications[index].read = true
                    }
                }
            } catch {
                print("Failed to mark as read: \(error)")
            }
        }
    }

    private func markAllAsRead() {
        Task {
            do {
                _ = try await sessionStore.transport.post("/api/notifications/mark-all-read", body: [:])
                DispatchQueue.main.async {
                    notifications = notifications.map { notification in
                        var updated = notification
                        updated.read = true
                        return updated
                    }
                }
            } catch {
                print("Failed to mark all as read: \(error)")
            }
        }
    }
}
