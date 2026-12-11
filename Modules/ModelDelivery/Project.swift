import ProjectDescription
import ProjectDescriptionHelpers

let project = Project.module(
    name: "ModelDelivery",
    resources: ["Resources/PrivacyInfo.xcprivacy"],
    dependencies: [
        .project(target: "ProductContracts", path: "../ProductContracts"),
    ]
)
