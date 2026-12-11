import ProjectDescription
import ProjectDescriptionHelpers

let project = Project.module(
    name: "ClassicContentCore",
    dependencies: [
        .project(target: "ProductContracts", path: "../ProductContracts"),
    ]
)
