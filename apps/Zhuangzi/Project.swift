import ProjectDescription
import ProjectDescriptionHelpers

let productValidationScript = #"""
ROOT="$SRCROOT/../.."
RELEASE_FLAG=""
# Draft content is allowed only when an internal TestFlight archive explicitly
# opts in. Normal Release/App Store builds must still pass every release gate.
if [ "$CONFIGURATION" = "Release" ] && [ "$ALLOW_DRAFT_TESTFLIGHT" != "YES" ]; then
  RELEASE_FLAG="--release"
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
        "../../RemoteModels/melo-en-fp32-v1.json",
        "../../RemoteModels/melo-en-fp32-v1/LICENSE-MeloTTS.txt",
    ],
    storeKitConfigurationPath: .relativeToRoot("apps/Zhuangzi/StoreKit/Configuration.storekit")
)
