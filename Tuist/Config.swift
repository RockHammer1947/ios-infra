import ProjectDescription

// Global Tuist configuration shared by every project in the workspace.
let config = Config(
    // Preserve the CI baseline while validating this release with local Xcode 27.
    compatibleXcodeVersions: [.upToNextMajor("16.0"), .upToNextMajor("26.0"), .upToNextMajor("27.0")]
)
