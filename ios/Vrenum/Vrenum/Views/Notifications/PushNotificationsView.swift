import SwiftUI
import UserNotifications

struct PushNotificationsView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var notificationsEnabled = false
    @State private var verificationAlerts = true
    @State private var paymentAlerts = true
    @State private var promotionalAlerts = false
    @State private var isLoading = false
    @State private var deviceToken: String?

    var body: some View {
        VStack(spacing: 16) {
            Text("Push Notifications")
                .font(.headline)

            VStack(spacing: 12) {
                Toggle("Enable Notifications", isOn: $notificationsEnabled)
                    .onChange(of: notificationsEnabled) { enabled in
                        if enabled {
                            requestNotificationPermission()
                        } else {
                            disableNotifications()
                        }
                    }

                Divider()

                VStack(spacing: 12) {
                    Toggle("Verification Alerts", isOn: $verificationAlerts)
                        .disabled(!notificationsEnabled)

                    Toggle("Payment Alerts", isOn: $paymentAlerts)
                        .disabled(!notificationsEnabled)

                    Toggle("Promotional Offers", isOn: $promotionalAlerts)
                        .disabled(!notificationsEnabled)
                }
                .opacity(notificationsEnabled ? 1 : 0.5)
            }
            .padding()
            .background(Color.gray.opacity(0.1))
            .cornerRadius(8)

            VStack(spacing: 12) {
                Text("Notification Types")
                    .font(.subheadline)
                    .frame(maxWidth: .infinity, alignment: .leading)

                VStack(alignment: .leading, spacing: 8) {
                    NotificationTypeRow(
                        icon: "checkmark.circle.fill",
                        title: "Verification Complete",
                        description: "When your SMS verification succeeds"
                    )

                    NotificationTypeRow(
                        icon: "xmark.circle.fill",
                        title: "Verification Failed",
                        description: "When verification encounters an error"
                    )

                    NotificationTypeRow(
                        icon: "creditcard.fill",
                        title: "Payment Received",
                        description: "When your payment is processed"
                    )

                    NotificationTypeRow(
                        icon: "star.fill",
                        title: "Special Offers",
                        description: "Exclusive deals and promotions"
                    )
                }
            }

            if let token = deviceToken {
                VStack(spacing: 8) {
                    Text("Device Registered")
                        .font(.caption)
                        .foregroundColor(.gray)
                    Text(token.prefix(20) + "...")
                        .font(.caption2)
                        .foregroundColor(.gray)
                        .monospaced()
                }
                .padding()
                .background(Color.green.opacity(0.1))
                .cornerRadius(8)
            }

            Spacer()
        }
        .padding()
        .onAppear(perform: loadSettings)
    }

    private func loadSettings() {
        Task {
            do {
                let response = try await sessionStore.transport.get("/api/push/settings")
                let settings = try JSONDecoder().decode(PushSettings.self, from: response)
                DispatchQueue.main.async {
                    notificationsEnabled = settings.enabled
                    verificationAlerts = settings.verificationAlerts
                    paymentAlerts = settings.paymentAlerts
                    promotionalAlerts = settings.promotionalAlerts
                    deviceToken = settings.deviceToken
                }
            } catch {
                print("Failed to load settings: \(error)")
            }
        }
    }

    private func requestNotificationPermission() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { granted, error in
            if granted {
                DispatchQueue.main.async {
                    UIApplication.shared.registerForRemoteNotifications()
                    registerDeviceToken()
                }
            }
        }
    }

    private func registerDeviceToken() {
        Task {
            do {
                _ = try await sessionStore.transport.post(
                    "/api/push/register",
                    body: ["enabled": true]
                )
                DispatchQueue.main.async {
                    saveSettings()
                }
            } catch {
                print("Failed to register device: \(error)")
            }
        }
    }

    private func disableNotifications() {
        Task {
            do {
                _ = try await sessionStore.transport.post(
                    "/api/push/register",
                    body: ["enabled": false]
                )
            } catch {
                print("Failed to disable notifications: \(error)")
            }
        }
    }

    private func saveSettings() {
        Task {
            do {
                _ = try await sessionStore.transport.post(
                    "/api/push/settings",
                    body: [
                        "verification_alerts": verificationAlerts,
                        "payment_alerts": paymentAlerts,
                        "promotional_alerts": promotionalAlerts
                    ]
                )
            } catch {
                print("Failed to save settings: \(error)")
            }
        }
    }
}

struct NotificationTypeRow: View {
    let icon: String
    let title: String
    let description: String

    var body: some View {
        HStack(spacing: 12) {
            Image(systemName: icon)
                .foregroundColor(.blue)
                .frame(width: 24)

            VStack(alignment: .leading, spacing: 2) {
                Text(title)
                    .font(.subheadline)
                Text(description)
                    .font(.caption)
                    .foregroundColor(.gray)
            }

            Spacer()
        }
        .padding(8)
        .background(Color.gray.opacity(0.05))
        .cornerRadius(6)
    }
}

struct PushSettings: Decodable {
    let enabled: Bool
    let verificationAlerts: Bool
    let paymentAlerts: Bool
    let promotionalAlerts: Bool
    let deviceToken: String?

    enum CodingKeys: String, CodingKey {
        case enabled
        case verificationAlerts = "verification_alerts"
        case paymentAlerts = "payment_alerts"
        case promotionalAlerts = "promotional_alerts"
        case deviceToken = "device_token"
    }
}
