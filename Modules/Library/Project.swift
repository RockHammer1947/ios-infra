import ProjectDescription
import ProjectDescriptionHelpers

// Reusable SwiftData persistence layer: bookmarks and per-chapter progress.
// Legacy mark fields remain schema-compatible with earlier app builds.
let project = Project.module(name: "Library")
