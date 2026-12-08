import SwiftUI

struct TicketsView: View {
    @EnvironmentObject var session: SessionStore
    @State private var tickets: [SupportTicket] = []
    @State private var isLoading = false
    @State private var showCreate = false
    @State private var subject = ""
    @State private var message = ""

    var body: some View {
        NavigationStack {
            VStack {
                if isLoading {
                    ProgressView()
                } else if tickets.isEmpty {
                    Text("No tickets").foregroundStyle(.secondary)
                } else {
                    List(tickets, id: \.id) { t in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(t.subject).font(.subheadline.bold())
                            Text(t.status).font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
            }
            .navigationTitle("Support")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button(action: { showCreate = true }) { Image(systemName: "plus") }
                }
            }
            .sheet(isPresented: $showCreate) {
                NavigationStack {
                    VStack(spacing: 16) {
                        TextField("Subject", text: $subject)
                            .padding().background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                        TextEditor(text: $message).frame(minHeight: 100)
                            .padding().background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                        Button(action: { Task { await create() } }) {
                            Text("Create").frame(maxWidth: .infinity).padding()
                                .background(Color.accentColor).foregroundStyle(.white)
                                .clipShape(RoundedRectangle(cornerRadius: 10))
                        }.disabled(subject.isEmpty || message.isEmpty)
                        Spacer()
                    }.padding().navigationTitle("New Ticket").navigationBarTitleDisplayMode(.inline)
                }
            }
            .onAppear { Task { await load() } }
        }
    }

    private func load() async {
        isLoading = true
        defer { isLoading = false }
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/support/tickets"))
            req.httpMethod = "GET"
            let (data, resp) = try await session.perform(req)
            if resp.statusCode == 200 {
                let body = try JSONDecoder().decode(TicketsResponse.self, from: data)
                await MainActor.run { tickets = body.tickets }
            }
        } catch {}
    }

    private func create() async {
        do {
            var req = URLRequest(url: Config.baseURL.appendingPathComponent("api/support/tickets"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: ["subject": subject, "message": message])
            let (_, resp) = try await session.perform(req)
            if resp.statusCode == 201 {
                await MainActor.run { showCreate = false; subject = ""; message = "" }
                await load()
            }
        } catch {}
    }
}

struct SupportTicket: Decodable {
    let id: String
    let subject: String
    let status: String
}

struct TicketsResponse: Decodable {
    let tickets: [SupportTicket]
}
