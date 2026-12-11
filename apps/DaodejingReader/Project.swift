import ProjectDescription
import ProjectDescriptionHelpers

let listeningQA = !ChangDaoReleaseResources.listeningQA.isEmpty

// Tao Te Ching: Chang Dao — composes ReaderFeature on the shared infra.
let project = Project.app(
    name: "DaodejingReader",
    bundleIdSuffix: listeningQA ? "daodejing.listeningqa" : "daodejing",
    displayName: listeningQA ? "Chang Dao QA" : "Chang Dao",
    // Version 1 is intentionally iPhone-only. iPad and Mac can be enabled
    // after their layouts and App Store assets have been verified.
    destinations: [.iPhone],
    deploymentTargets: .iOS("17.0"),
    launchBackgroundColorName: "LaunchBackground",
    scripts: listeningQA ? [.pre(script: "test \"$CONFIGURATION\" = Debug || { echo 'Listening QA is Debug only'; exit 1; }",
                                 name: "Guard diagnostic listening resources")] : [],
    dependencies: [
        .project(target: "AppCore", path: "../../Modules/AppCore"),
        .project(target: "DesignSystem", path: "../../Modules/DesignSystem"),
        .project(target: "DaodejingContent", path: "../../Modules/DaodejingContent"),
        .project(target: "Purchases", path: "../../Modules/Purchases"),
        .project(target: "Library", path: "../../Modules/Library"),
        .project(target: "Audio", path: "../../Modules/Audio"),
        .project(target: "ReaderFeature", path: "../../Modules/ReaderFeature"),
    ],
    additionalResources: [
        // The signed manifest is tiny; the 175 MB immutable model payload is
        // downloaded from R2 after first launch and never ships in the IPA.
        "../../RemoteModels/melo-en-fp32-v1.json",
        "../../RemoteModels/melo-en-fp32-v1/LICENSE-MeloTTS.txt",
    ] + ChangDaoReleaseResources.app,
    storeKitConfigurationPath: .relativeToRoot("apps/DaodejingReader/StoreKit/Configuration.storekit")
)
