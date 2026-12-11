import ProjectDescription

// Global Tuist configuration shared by every project in the workspace.
let config = Config(
    // Keep the CI toolchain and the versions used for local iOS archives.
    compatibleXcodeVersions: [.upToNextMajor("16.0"), .upToNextMajor("26.0"), .upToNextMajor("27.0")]
)
