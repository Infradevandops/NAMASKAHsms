import SwiftUI
import AVFoundation

struct VoiceVerificationView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var phoneNumber = ""
    @State private var selectedCountry = "US"
    @State private var voiceNumber: String?
    @State private var callStatus = "pending"
    @State private var transcription: String?
    @State private var isLoading = false
    @State private var showAudioPlayer = false
    @State private var audioURL: URL?
    @State private var verificationId: String?

    var body: some View {
        VStack(spacing: 16) {
            Text("Voice Verification")
                .font(.headline)

            if voiceNumber == nil {
                VStack(spacing: 12) {
                    TextField("Phone Number", text: $phoneNumber)
                        .textFieldStyle(.roundedBorder)
                        .keyboardType(.phonePad)

                    Picker("Country", selection: $selectedCountry) {
                        Text("US").tag("US")
                        Text("UK").tag("UK")
                        Text("IN").tag("IN")
                    }
                    .pickerStyle(.segmented)

                    Button(action: requestVoiceCall) {
                        if isLoading {
                            ProgressView()
                        } else {
                            Text("Request Voice Call")
                        }
                    }
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color.blue)
                    .foregroundColor(.white)
                    .cornerRadius(8)
                    .disabled(isLoading || phoneNumber.isEmpty)
                }
            } else {
                VStack(spacing: 12) {
                    HStack {
                        Image(systemName: "phone.fill")
                            .foregroundColor(.green)
                        Text("Call incoming to: \(voiceNumber!)")
                            .font(.subheadline)
                    }

                    HStack {
                        Image(systemName: statusIcon)
                            .foregroundColor(statusColor)
                        Text(callStatus.capitalized)
                            .font(.subheadline)
                    }

                    if let transcription = transcription {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Transcription:")
                                .font(.caption)
                                .foregroundColor(.gray)
                            Text(transcription)
                                .font(.body)
                                .padding()
                                .background(Color.gray.opacity(0.1))
                                .cornerRadius(8)
                        }
                    }

                    if let audioURL = audioURL {
                        Button(action: { showAudioPlayer = true }) {
                            HStack {
                                Image(systemName: "speaker.wave.2.fill")
                                Text("Play Recording")
                            }
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color.green)
                            .foregroundColor(.white)
                            .cornerRadius(8)
                        }
                    }

                    Button(action: checkStatus) {
                        Text("Check Status")
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color.gray)
                            .foregroundColor(.white)
                            .cornerRadius(8)
                    }

                    Button(action: resetVerification) {
                        Text("New Verification")
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color.red)
                            .foregroundColor(.white)
                            .cornerRadius(8)
                    }
                }
            }

            Spacer()
        }
        .padding()
        .sheet(isPresented: $showAudioPlayer) {
            if let url = audioURL {
                AudioPlayerView(url: url)
            }
        }
        .onAppear(perform: pollStatus)
    }

    private var statusIcon: String {
        switch callStatus {
        case "completed": return "checkmark.circle.fill"
        case "failed": return "xmark.circle.fill"
        default: return "clock.fill"
        }
    }

    private var statusColor: Color {
        switch callStatus {
        case "completed": return .green
        case "failed": return .red
        default: return .orange
        }
    }

    private func requestVoiceCall() {
        isLoading = true
        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/verify/voice/create",
                    body: ["phone_number": phoneNumber, "country": selectedCountry]
                )
                let result = try JSONDecoder().decode(VoiceVerificationResult.self, from: response)
                DispatchQueue.main.async {
                    voiceNumber = result.voiceNumber
                    verificationId = result.id
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func checkStatus() {
        guard let id = verificationId else { return }
        Task {
            do {
                let response = try await sessionStore.transport.get("/api/verify/voice/\(id)/status")
                let status = try JSONDecoder().decode(VoiceStatus.self, from: response)
                DispatchQueue.main.async {
                    callStatus = status.status
                    transcription = status.transcription
                    if let recordingUrl = status.recordingUrl {
                        audioURL = URL(string: recordingUrl)
                    }
                }
            } catch {
                print("Status check failed: \(error)")
            }
        }
    }

    private func pollStatus() {
        Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { _ in
            if callStatus == "pending" {
                checkStatus()
            }
        }
    }

    private func resetVerification() {
        voiceNumber = nil
        callStatus = "pending"
        transcription = nil
        audioURL = nil
        verificationId = nil
        phoneNumber = ""
    }
}

struct VoiceVerificationResult: Decodable {
    let id: String
    let voiceNumber: String

    enum CodingKeys: String, CodingKey {
        case id
        case voiceNumber = "voice_number"
    }
}

struct VoiceStatus: Decodable {
    let status: String
    let transcription: String?
    let recordingUrl: String?

    enum CodingKeys: String, CodingKey {
        case status
        case transcription
        case recordingUrl = "recording_url"
    }
}

struct AudioPlayerView: UIViewControllerRepresentable {
    let url: URL

    func makeUIViewController(context: Context) -> AVPlayerViewController {
        let controller = AVPlayerViewController()
        controller.player = AVPlayer(url: url)
        return controller
    }

    func updateUIViewController(_ uiViewController: AVPlayerViewController, context: Context) {}
}
