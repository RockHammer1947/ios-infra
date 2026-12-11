import ProjectDescription
import ProjectDescriptionHelpers

// Local review builds can inject a MeloTTS directory without making it part
// of the normal project or a future App Store archive. When the variable is
// absent, the existing signed remote-model manifest remains the only source.
let localNarrationResources: [ResourceFileElement] = {
    let path = Environment.zhuangziLocalTtsPath.getString(default: "")
    guard !path.isEmpty else { return [] }
    return [.folderReference(path: .relativeToRoot(path))]
}()

let productValidationScript = #"""
ROOT="$SRCROOT/../.."
RELEASE_FLAG=""
# Candidate archives precede store setup; --release remains the separate
# submission gate. Draft content is allowed only for opted-in internal testing.
if [ "$CONFIGURATION" = "Release" ] && [ "$ALLOW_DRAFT_TESTFLIGHT" != "YES" ]; then
  RELEASE_FLAG="--release-artifact"
fi
python3 "$ROOT/scripts/validate_product_specs.py" \
  --repository-root "$ROOT" \
  --spec "$ROOT/Products/Zhuangzi/product.json" \
  $RELEASE_FLAG
"""#

let project = Project.app(
    name: "Zhuangzi",
    bundleIdSuffix: "zhuangzi",
    displayName: "Zhuangzi: Taoist Stories",
    buildNumber: "11",
    destinations: [.iPhone],
    deploymentTargets: .iOS("17.0"),
    launchBackgroundColorName: "LaunchBackground",
    appIconName: "AppIcon",
    scripts: [
        .pre(
            script: productValidationScript,
            name: "Validate Zhuangzi Product Contract",
            basedOnDependencyAnalysis: false
        ),
    ],
    dependencies: [
        .project(target: "AppCore", path: "../../Modules/AppCore"),
        .project(target: "ProductContracts", path: "../../Modules/ProductContracts"),
        .project(target: "ClassicContentCore", path: "../../Modules/ClassicContentCore"),
        .project(target: "Audio", path: "../../Modules/Audio"),
        .project(target: "ModelDelivery", path: "../../Modules/ModelDelivery"),
        .project(target: "Purchases", path: "../../Modules/Purchases"),
        .project(target: "ZhuangziExperience", path: "../../Modules/ZhuangziExperience"),
    ],
    additionalResources: [
        "../../Products/Zhuangzi/product.json",
        "../../Products/Zhuangzi/Content/manifest.json",
        "../../Products/Zhuangzi/Content/access-grants.json",
        "../../Products/Zhuangzi/Legal/THIRD_PARTY_NOTICES.txt",
        "../../Products/Zhuangzi/Legal/ONNXRUNTIME_THIRD_PARTY_NOTICES.txt",
        "../../RemoteModels/melo-en-fp32-v1.json",
        "../../RemoteModels/melo-en-fp32-v1/LICENSE-MeloTTS.txt",
    ] + localNarrationResources,
    storeKitConfigurationPath: .relativeToRoot("apps/Zhuangzi/StoreKit/Configuration.storekit")
)
