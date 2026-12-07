import Foundation

enum Config {
    // Switch scheme to "Vrenum Dev" to hit local server
    #if DEBUG
    static let baseURL = URL(string: "http://localhost:8000")!
    #else
    static let baseURL = URL(string: "https://vrenum.app")!
    #endif
}
