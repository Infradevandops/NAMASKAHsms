import SwiftUI

struct KYCUploadView: View {
    @EnvironmentObject var session: SessionStore
    @State private var documents: [KYCDocument] = []
    @State private var isLoading = false
    @State private var selectedDocType = "passport"

    let docTypes = ["passport", "id", "license"]

    var body: some View {
        NavigationStack {
            VStack(spacing: 16) {
                VStack(spacing: 12) {
                    Text("Upload Document").font(.headline)
                    Picker("Type", selection: $selectedDocType) {
                        ForEach(docTypes, id: \.self) { Text($0.capitalized).tag($0) }
                    }.pickerStyle(.segmented)
                    Button(action: {}) {
                        Label("Select Photo", systemImage: "photo")
                            .frame(maxWidth: .infinity).padding()
                            .background(Color.accentColor).foregroundStyle(.white)
                            .clipShape(RoundedRectangle(cornerRadius: 10))
                    }
                }.padding()

                VStack(alignment: .leading, spacing: 12) {
                    Text("Documents").font(.headline)
                    if isLoading {
                        ProgressView()
                    } else if documents.isEmpty {
                        Text("No documents").foregroundStyle(.secondary)
                    } else {
                        List(documents, id: \.id) { doc in
                            VStack(alignment: .leading, spacing: 4) {
                                Text(doc.type.capitalized).font(.subheadline.bold())
                                Text(doc.uploadedAt).font(.caption).foregroundStyle(.secondary)
                            }
                        }
                    }
                }
                Spacer()
            }
            .navigationTitle("KYC")
            .onAppear { Task { await loadDocuments() } }
        }
    }

    private func loadDocuments() async {
        isLoading = true
        defer { isLoading = false }
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/kyc/documents"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(DocumentsResponse.self, from: data)
                await MainActor.run { documents = body.documents }
            }
        } catch {}
    }
}

struct KYCDocument: Decodable {
    let id: String
    let type: String
    let uploadedAt: String
}

struct DocumentsResponse: Decodable {
    let documents: [KYCDocument]
}
