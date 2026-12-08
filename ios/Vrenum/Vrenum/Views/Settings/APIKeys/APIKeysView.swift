import SwiftUI

struct APIKeysView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var apiKeys: [APIKey] = []
    @State private var showNewKeySheet = false
    @State private var isLoading = false
    @State private var newKeyValue: String?

    struct APIKey: Decodable, Identifiable {
        let id: String
        let name: String
        let createdAt: String
        let lastUsed: String?

        enum CodingKeys: String, CodingKey {
            case id
            case name
            case createdAt = "created_at"
            case lastUsed = "last_used"
        }
    }

    var body: some View {
        VStack(spacing: 16) {
            HStack {
                Text("API Keys")
                    .font(.headline)
                Spacer()
                Button(action: { showNewKeySheet = true }) {
                    Image(systemName: "plus.circle.fill")
                        .font(.title3)
                }
            }

            if isLoading {
                ProgressView()
            } else if apiKeys.isEmpty {
                Text("No API keys yet")
                    .foregroundColor(.gray)
                    .frame(maxWidth: .infinity, alignment: .center)
            } else {
                List {
                    ForEach(apiKeys) { key in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(key.name)
                                .font(.headline)
                            Text("Created: \(key.createdAt)")
                                .font(.caption)
                                .foregroundColor(.gray)
                            if let lastUsed = key.lastUsed {
                                Text("Last used: \(lastUsed)")
                                    .font(.caption)
                                    .foregroundColor(.gray)
                            }
                        }
                        .swipeActions {
                            Button(role: .destructive) {
                                deleteKey(key.id)
                            } label: {
                                Label("Delete", systemImage: "trash")
                            }
                        }
                    }
                }
            }

            Spacer()
        }
        .padding()
        .onAppear(perform: loadKeys)
        .sheet(isPresented: $showNewKeySheet) {
            NewAPIKeySheet(
                onGenerate: generateKey,
                onDismiss: { showNewKeySheet = false }
            )
        }
    }

    private func loadKeys() {
        isLoading = true
        Task {
            do {
                let response = try await sessionStore.transport.get("/api/keys")
                let keys = try JSONDecoder().decode([APIKey].self, from: response)
                DispatchQueue.main.async {
                    apiKeys = keys
                    isLoading = false
                }
            } catch {
                DispatchQueue.main.async {
                    isLoading = false
                }
            }
        }
    }

    private func generateKey(name: String) {
        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/keys/generate",
                    body: ["name": name]
                )
                let result = try JSONDecoder().decode(GeneratedKey.self, from: response)
                DispatchQueue.main.async {
                    newKeyValue = result.key
                    showNewKeySheet = false
                    loadKeys()
                }
            } catch {
                print("Failed to generate key: \(error)")
            }
        }
    }

    private func deleteKey(_ id: String) {
        Task {
            do {
                _ = try await sessionStore.transport.delete("/api/keys/\(id)")
                DispatchQueue.main.async {
                    loadKeys()
                }
            } catch {
                print("Failed to delete key: \(error)")
            }
        }
    }
}

struct NewAPIKeySheet: View {
    @State private var keyName = ""
    let onGenerate: (String) -> Void
    let onDismiss: () -> Void

    var body: some View {
        NavigationView {
            VStack(spacing: 16) {
                TextField("Key Name", text: $keyName)
                    .textFieldStyle(.roundedBorder)

                Button(action: { onGenerate(keyName) }) {
                    Text("Generate")
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.blue)
                        .foregroundColor(.white)
                        .cornerRadius(8)
                }
                .disabled(keyName.isEmpty)

                Spacer()
            }
            .padding()
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button("Cancel", action: onDismiss)
                }
            }
        }
    }
}

struct GeneratedKey: Decodable {
    let key: String
}
