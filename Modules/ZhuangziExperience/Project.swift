import ProjectDescription
import ProjectDescriptionHelpers

let project = Project.module(
    name: "ZhuangziExperience",
    dependencies: [
        .project(target: "Audio", path: "../Audio"),
        .project(target: "ProductContracts", path: "../ProductContracts"),
        .project(target: "ClassicContentCore", path: "../ClassicContentCore"),
        .project(target: "ModelDelivery", path: "../ModelDelivery"),
        .project(target: "Purchases", path: "../Purchases"),
    ]
)
