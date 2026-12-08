import SwiftUI

struct GDPRExportView: View {
    @EnvironmentObject var sessionStore: SessionStore
    @State private var exportFormats: [ExportFormat] = []
    @State private var selectedFormat = "json"
    @State private var isExporting = false
    @State private var exportStatus: String?
    @State private var downloadURL: URL?
    @State private var showDownload = false

    struct ExportFormat: Identifiable {
        let id: String
        let name: String
        let description: String
    }

    var body: some View {
        VStack(spacing: 16) {
            Text("GDPR Data Export")
                .font(.headline)

            Text("Download your personal data in your preferred format")
                .font(.caption)
                .foregroundColor(.gray)

            VStack(spacing: 12) {
                ForEach(exportFormats) { format in
                    Button(action: { selectedFormat = format.id }) {
                        HStack {
                            VStack(alignment: .leading, spacing: 4) {
                                Text(format.name)
                                    .font(.subheadline)
                                    .foregroundColor(.primary)
                                Text(format.description)
                                    .font(.caption)
                                    .foregroundColor(.gray)
                            }
                            Spacer()
                            if selectedFormat == format.id {
                                Image(systemName: "checkmark.circle.fill")
                                    .foregroundColor(.blue)
                            }
                        }
                        .padding()
                        .background(Color.gray.opacity(0.1))
                        .cornerRadius(8)
                    }
                }
            }

            VStack(spacing: 12) {
                Text("Includes:")
                    .font(.caption)
                    .foregroundColor(.gray)
                    .frame(maxWidth: .infinity, alignment: .leading)

                VStack(alignment: .leading, spacing: 6) {
                    ForEach(["Profile information", "Verification history", "Transactions", "API keys", "Settings"], id: \.self) { item in
                        HStack {
                            Image(systemName: "checkmark.circle.fill")
                                .foregroundColor(.green)
                                .font(.caption)
                            Text(item)
                                .font(.caption)
                        }
                    }
                }
            }

            if let status = exportStatus {
                HStack {
                    Image(systemName: "info.circle.fill")
                        .foregroundColor(.blue)
                    Text(status)
                        .font(.caption)
                }
                .padding()
                .background(Color.blue.opacity(0.1))
                .cornerRadius(8)
            }

            Button(action: requestExport) {
                if isExporting {
                    ProgressView()
                } else {
                    Text("Request Export")
                }
            }
            .frame(maxWidth: .infinity)
            .padding()
            .background(Color.blue)
            .foregroundColor(.white)
            .cornerRadius(8)
            .disabled(isExporting)

            if let _ = downloadURL {
                Button(action: { showDownload = true }) {
                    HStack {
                        Image(systemName: "arrow.down.circle.fill")
                        Text("Download Export")
                    }
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color.green)
                    .foregroundColor(.white)
                    .cornerRadius(8)
                }
            }

            Spacer()
        }
        .padding()
        .onAppear(perform: loadFormats)
    }

    private func loadFormats() {
        exportFormats = [
            ExportFormat(id: "json", name: "JSON", description: "Machine-readable format"),
            ExportFormat(id: "csv", name: "CSV", description: "Spreadsheet format"),
            ExportFormat(id: "pdf", name: "PDF", description: "Human-readable format")
        ]
    }

    private func requestExport() {
        isExporting = true
        exportStatus = "Preparing your export..."
        Task {
            do {
                let response = try await sessionStore.transport.post(
                    "/api/gdpr/export",
                    body: ["format": selectedFormat]
                )
                let result = try JSONDecoder().decode(ExportResult.self, from: response)
                DispatchQueue.main.async {
                    exportStatus = "Export ready! Download will start shortly."
                    downloadURL = URL(string: result.downloadUrl)
                    isExporting = false
                }
            } catch {
                DispatchQueue.main.async {
                    exportStatus = "Export failed. Please try again."
                    isExporting = false
                }
            }
        }
    }
}

struct ExportResult: Decodable {
    let downloadUrl: String

    enum CodingKeys: String, CodingKey {
        case downloadUrl = "download_url"
    }
}
