import ProjectDescription
import ProjectDescriptionHelpers

let project = Project.module(
    name: "ModelDelivery",
    dependencies: [
        .project(target: "ProductContracts", path: "../ProductContracts"),
    ]
)
