import ProjectDescription
import ProjectDescriptionHelpers

let project = Project.module(
    name: "ZhuangziExperience",
    dependencies: [
        .project(target: "ProductContracts", path: "../ProductContracts"),
        .project(target: "ClassicContentCore", path: "../ClassicContentCore"),
        .project(target: "Purchases", path: "../Purchases"),
    ]
)
