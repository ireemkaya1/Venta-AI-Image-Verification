import PhotosUI
import SwiftUI

struct AnalyzeView: View {
    @State private var viewModel: AnalyzeViewModel
    @Binding var navigationPath: NavigationPath
    @State private var showError = false

    init(viewModel: AnalyzeViewModel, navigationPath: Binding<NavigationPath>) {
        _viewModel = State(initialValue: viewModel)
        _navigationPath = navigationPath
    }

    var body: some View {
        NavigationStack(path: $navigationPath) {
            ZStack {
                Theme.appBackground.ignoresSafeArea()
                ambientGlow.ignoresSafeArea().allowsHitTesting(false)

                VStack(alignment: .leading, spacing: 22) {
                    brandHeader

                    workspaceCard

                    analyzeButton
                }
                .padding(.horizontal, 20)
                .padding(.top, 12)
                .padding(.bottom, 16)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)

                if viewModel.isLoading {
                    LoadingOverlayView(title: "Analyzing image…")
                }
            }
            .preferredColorScheme(.dark)
            .navigationBarHidden(true)
            .alert("Something went wrong", isPresented: $showError, presenting: viewModel.errorMessage) { _ in
                Button("OK") { viewModel.errorMessage = nil }
            } message: { Text($0) }
            .onChange(of: viewModel.errorMessage) { _, v in showError = v != nil }
            .navigationDestination(for: ImageAnalysisResponse.self) { response in
                ResultView(response: response) {
                    navigationPath = NavigationPath()
                    viewModel.reset()
                }
            }
        }
    }

    // MARK: - Header

    private var brandHeader: some View {
        HStack(alignment: .center, spacing: 14) {
            ZStack {
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .fill(Brand.bgElevated)
                    .frame(width: 50, height: 50)
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .strokeBorder(Brand.primary.opacity(0.40), lineWidth: 1)
                    .frame(width: 50, height: 50)
                Image(systemName: "checkmark.shield.fill")
                    .font(.system(size: 22, weight: .semibold))
                    .foregroundStyle(Brand.primary)
            }
            .neonGlow(Brand.primary, radius: 10, opacity: 0.35)

            VStack(alignment: .leading, spacing: 2) {
                Text("Vanta")
                    .font(.system(size: 28, weight: .bold, design: .rounded))
                    .foregroundStyle(Brand.textPrimary)
                Text("AI Image Verification")
                    .font(.subheadline)
                    .foregroundStyle(Brand.textSecondary)
            }

            Spacer(minLength: 0)
        }
    }

    /// Diffuse neon halo behind the workspace card.
    private var ambientGlow: some View {
        GeometryReader { geo in
            ZStack {
                Circle()
                    .fill(Brand.primary.opacity(0.18))
                    .frame(width: geo.size.width * 0.85)
                    .blur(radius: 90)
                    .offset(x: -geo.size.width * 0.25, y: -geo.size.height * 0.15)
                Circle()
                    .fill(Brand.secondary.opacity(0.12))
                    .frame(width: geo.size.width * 0.7)
                    .blur(radius: 90)
                    .offset(x: geo.size.width * 0.30, y: geo.size.height * 0.10)
            }
        }
    }

    // MARK: - Workspace card

    private var workspaceCard: some View {
        VStack(spacing: 0) {
            if let image = viewModel.previewImage {
                imagePreviewContent(image: image)
            } else {
                emptyPickerContent
            }
        }
        .frame(maxWidth: .infinity)
        .background(
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .fill(Brand.bgSurface)
        )
        .overlay(
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .strokeBorder(
                    viewModel.previewImage == nil
                        ? Brand.border
                        : Brand.primary.opacity(0.35),
                    lineWidth: 1
                )
        )
        .shadow(color: Theme.surfaceShadow(), radius: 18, x: 0, y: 10)
    }

    private var emptyPickerContent: some View {
        PhotosPicker(
            selection: Binding(
                get: { viewModel.pickerItem },
                set: { item in Task { await viewModel.handlePickerSelection(item) } }
            ),
            matching: .images,
            photoLibrary: .shared()
        ) {
            VStack(spacing: 16) {
                ZStack {
                    Circle()
                        .fill(Brand.bgElevated)
                        .frame(width: 76, height: 76)
                    Circle()
                        .strokeBorder(Brand.primary.opacity(0.40), lineWidth: 1)
                        .frame(width: 76, height: 76)
                    Image(systemName: "photo.on.rectangle.angled")
                        .font(.system(size: 32, weight: .medium))
                        .foregroundStyle(Brand.primary)
                }
                .neonGlow(Brand.primary, radius: 14, opacity: 0.35)

                VStack(spacing: 6) {
                    Text("Select Image")
                        .font(.headline)
                        .foregroundStyle(Brand.textPrimary)
                    Text("Tap to choose from your library")
                        .font(.subheadline)
                        .foregroundStyle(Brand.textSecondary)
                }

                Text("JPG · PNG · HEIC · WEBP · GIF")
                    .font(.caption.weight(.medium))
                    .foregroundStyle(Brand.textTertiary)
            }
            .frame(maxWidth: .infinity)
            .frame(height: 280)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }

    private func imagePreviewContent(image: UIImage) -> some View {
        VStack(spacing: 0) {
            Image(uiImage: image)
                .resizable()
                .scaledToFill()
                .frame(maxWidth: .infinity)
                .frame(height: 200)
                .clipped()

            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text("Ready to analyze")
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(Brand.textPrimary)
                    Text(viewModel.fileName.isEmpty ? "Selected image" : viewModel.fileName)
                        .font(.caption)
                        .foregroundStyle(Brand.textSecondary)
                        .lineLimit(1)
                }

                Spacer()

                PhotosPicker(
                    selection: Binding(
                        get: { viewModel.pickerItem },
                        set: { item in Task { await viewModel.handlePickerSelection(item) } }
                    ),
                    matching: .images,
                    photoLibrary: .shared()
                ) {
                    Text("Change")
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(Brand.primary)
                        .padding(.horizontal, 14)
                        .padding(.vertical, 8)
                        .background(
                            Capsule().fill(Brand.primary.opacity(0.16))
                        )
                        .overlay(
                            Capsule().strokeBorder(Brand.primary.opacity(0.45), lineWidth: 0.8)
                        )
                }
                .buttonStyle(.plain)
            }
            .padding(14)
        }
        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
    }

    // MARK: - Analyze button

    private var analyzeButton: some View {
        let ready = viewModel.previewImage != nil

        return Button {
            UIImpactFeedbackGenerator(style: .medium).impactOccurred()
            Task {
                await viewModel.analyze()
                if let result = viewModel.consumeResult() {
                    navigationPath.append(result)
                }
            }
        } label: {
            HStack(spacing: 10) {
                Image(systemName: ready ? "sparkles" : "photo")
                    .font(.headline)
                Text("Analyze Image")
                    .font(.headline)
            }
            .frame(maxWidth: .infinity)
            .frame(height: 56)
            .foregroundStyle(ready ? .black : Brand.textTertiary)
            .background(
                ZStack {
                    RoundedRectangle(cornerRadius: 18, style: .continuous)
                        .fill(ready ? AnyShapeStyle(Theme.brandGradient) : AnyShapeStyle(Brand.bgElevated))
                    RoundedRectangle(cornerRadius: 18, style: .continuous)
                        .strokeBorder(
                            ready ? Brand.primary.opacity(0.55) : Brand.border,
                            lineWidth: ready ? 0.8 : 1
                        )
                }
            )
            .shadow(color: ready ? Brand.primary.opacity(0.55) : .clear, radius: 18, y: 6)
        }
        .buttonStyle(.plain)
        .disabled(!ready || viewModel.isLoading)
        .opacity(viewModel.isLoading ? 0.6 : 1)
        .animation(.easeInOut(duration: 0.2), value: ready)
    }
}
