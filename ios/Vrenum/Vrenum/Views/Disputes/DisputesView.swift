import SwiftUI

struct DisputesView: View {
    @EnvironmentObject var session: SessionStore
    @State private var disputes: [Dispute] = []
    @State private var isLoading = false
    @State private var showCreate = false
    @State private var service = ""
    @State private var reason = ""

    var body: some View {
        NavigationStack {
            VStack {
                if isLoading {
                    ProgressView()
                } else if disputes.isEmpty {
                    Text("No disputes").foregroundStyle(.secondary)
                } else {
                    List(disputes, id: \.id) { d in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(d.service).font(.subheadline.bold())
                            Text(d.status).font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
            }
            .navigationTitle("Disputes")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button(action: { showCreate = true }) { Image(systemName: "plus") }
                }
            }
            .sheet(isPresented: $showCreate) {
                NavigationStack {
                    VStack(spacing: 16) {
                        TextField("Service", text: $service)
                            .padding().background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                        TextEditor(text: $reason).frame(minHeight: 100)
                            .padding().background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                        Button(action: { Task { await create() } }) {
                            Text("Create").frame(maxWidth: .infinity).padding()
                                .background(Color.accentColor).foregroundStyle(.white)
                                .clipShape(RoundedRectangle(cornerRadius: 10))
                        }.disabled(service.isEmpty || reason.isEmpty)
                        Spacer()
                    }.padding().navigationTitle("New Dispute").navigationBarTitleDisplayMode(.inline)
                }
            }
            .onAppear { Task { await load() } }
        }
    }

    private func load() async {
        isLoading = true
        defer { isLoading = false }
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/disputes"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(DisputesResponse.self, from: data)
                await MainActor.run { disputes = body.disputes }
            }
        } catch {}
    }

    private func create() async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/disputes"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: ["service": service, "reason": reason])
            let (_, resp) = try await session.perform(req)
            if resp.statusCode == 201 {
                await MainActor.run { showCreate = false; service = ""; reason = "" }
                await load()
            }
        } catch {}
    }
}

struct Dispute: Decodable {
    let id: String
    let service: String
    let status: String
}

struct DisputesResponse: Decodable {
    let disputes: [Dispute]
}
