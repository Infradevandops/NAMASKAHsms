import SwiftUI

struct SplashView: View {
    var body: some View {
        VStack(spacing: 16) {
            Spacer()
            Text("Vrenum")
                .font(.largeTitle.bold())
            ProgressView()
            Spacer()
        }
    }
}
