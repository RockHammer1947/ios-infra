plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.compose.compiler)
}

// Only this app resolves the private, inspected Melo-only native rebuild.
// Shared core compilation and Chang Dao retain their existing dependency.
configurations.configureEach {
    resolutionStrategy.dependencySubstitution {
        substitute(module("com.k2fsa:sherpa-onnx"))
            .using(module("com.rockhammerlabs.native:sherpa-onnx-zhuangzi:1.13.4-noespeak1"))
            .because("Zhuangzi does not distribute the unused espeak/Piper implementation")
    }
}

// An explicit runtime allowlist prevents new store artwork, editorial notes,
// or downloaded model files from silently becoming application assets.
val stageZhuangziAssets = tasks.register<Sync>("stageZhuangziAssets") {
    into(layout.buildDirectory.dir("generated/zhuangziAssets"))
    from("../../../Products/Zhuangzi") {
        include("product.json", "Content/*.json", "Store/store.json",
            "Legal/THIRD_PARTY_NOTICES-Android.txt", "Legal/ONNXRUNTIME_THIRD_PARTY_NOTICES.txt")
    }
    from("../../../RemoteModels") {
        include("melo-en-fp32-v1.json", "melo-en-fp32-v1/LICENSE-MeloTTS.txt")
    }
    from("../../../Modules/ZhuangziExperience/Resources") {
        include("zhuangzi-*.json")
    }
}

// Separate from Chang Dao: selecting this module must not implicitly reuse
// another app's upload key merely because its environment is populated.
val zhuangziSigning = mapOf(
    "storeFile" to providers.environmentVariable("ZHUANGZI_ANDROID_KEYSTORE_PATH").orNull,
    "storePassword" to providers.environmentVariable("ZHUANGZI_ANDROID_KEYSTORE_PASSWORD").orNull,
    "keyAlias" to providers.environmentVariable("ZHUANGZI_ANDROID_KEY_ALIAS").orNull,
    "keyPassword" to providers.environmentVariable("ZHUANGZI_ANDROID_KEY_PASSWORD").orNull,
)
val hasZhuangziSigning = zhuangziSigning.values.all { !it.isNullOrBlank() }
require(!zhuangziSigning.values.any { !it.isNullOrBlank() } || hasZhuangziSigning) {
    "Set all four ZHUANGZI_ANDROID_KEYSTORE_* / ZHUANGZI_ANDROID_KEY_* values, or none."
}

android {
    namespace = "com.rockhammerlabs.zhuangzi"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.rockhammerlabs.zhuangzi"
        minSdk = 26
        targetSdk = 37
        versionCode = 5
        versionName = "1.0.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    signingConfigs {
        if (hasZhuangziSigning) {
            create("release") {
                storeFile = file(zhuangziSigning.getValue("storeFile")!!)
                storePassword = zhuangziSigning.getValue("storePassword")
                keyAlias = zhuangziSigning.getValue("keyAlias")
                keyPassword = zhuangziSigning.getValue("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
            signingConfig = signingConfigs.findByName("release")
        }
    }

    buildFeatures { compose = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    sourceSets.named("main") {
        // AGP disallows Providers here; preBuild explicitly owns generation.
        assets.directories.add(layout.buildDirectory.dir("generated/zhuangziAssets").get().asFile.absolutePath)
    }
}

tasks.named("preBuild").configure { dependsOn(stageZhuangziAssets) }
val validateZhuangziReleaseSigning = tasks.register("validateZhuangziReleaseSigning") {
    doLast {
        check(hasZhuangziSigning) {
            "Zhuangzi release signing is not configured. Use its four product-scoped signing variables; unsigned release uploads are not allowed."
        }
    }
}
val validateZhuangziNativeEngine = tasks.register<Exec>("validateZhuangziNativeEngine") {
    val repositoryRoot = rootProject.projectDir.parentFile
    commandLine("python3", repositoryRoot.resolve("scripts/sherpa-onnx-espeak-free/android-build.py").absolutePath,
        "--verify-aar", repositoryRoot.resolve("android/local-maven/com/rockhammerlabs/native/sherpa-onnx-zhuangzi/1.13.4-noespeak1/sherpa-onnx-zhuangzi-1.13.4-noespeak1.aar").absolutePath,
        "--record", repositoryRoot.resolve("Products/Zhuangzi/Legal/android-native-build.json").absolutePath)
}
tasks.matching { it.name == "preReleaseBuild" }.configureEach {
    dependsOn(validateZhuangziReleaseSigning, validateZhuangziNativeEngine)
}

// Validate actual R8 output, not just the presence of a keep-rule string.
val validateZhuangziNativeMapping = tasks.register<Exec>("validateZhuangziNativeMapping") {
    dependsOn("minifyReleaseWithR8")
    val repositoryRoot = rootProject.projectDir.parentFile
    commandLine("python3", repositoryRoot.resolve("scripts/sherpa-onnx-espeak-free/android-build.py").absolutePath,
        "--verify-mapping", layout.buildDirectory.file("outputs/mapping/release/mapping.txt").get().asFile.absolutePath)
}
tasks.matching { it.name == "bundleRelease" || it.name == "assembleRelease" }.configureEach {
    dependsOn(validateZhuangziNativeMapping)
}

val validateZhuangziProduct = tasks.register<Exec>("validateZhuangziProduct") {
    val repositoryRoot = rootProject.projectDir.parentFile
    commandLine(
        buildList {
            add("python3")
            add(repositoryRoot.resolve("scripts/validate_product_specs.py").absolutePath)
            add("--repository-root")
            add(repositoryRoot.absolutePath)
            add("--spec")
            add(repositoryRoot.resolve("Products/Zhuangzi/product.json").absolutePath)
        },
    )
}

val validateZhuangziReleaseProduct = tasks.register<Exec>("validateZhuangziReleaseProduct") {
    val repositoryRoot = rootProject.projectDir.parentFile
    commandLine("python3", repositoryRoot.resolve("scripts/validate_product_specs.py").absolutePath,
        "--repository-root", repositoryRoot.absolutePath,
        "--spec", repositoryRoot.resolve("Products/Zhuangzi/product.json").absolutePath, "--release-artifact")
}

// Store setup requires a first Billing-enabled upload. The Play submission
// check requires evidence for the actual candidate, independent of the iOS draft.
tasks.register<Exec>("validateZhuangziSubmission") {
    val repositoryRoot = rootProject.projectDir.parentFile
    commandLine("python3", repositoryRoot.resolve("scripts/validate_product_specs.py").absolutePath,
        "--repository-root", repositoryRoot.absolutePath,
        "--spec", repositoryRoot.resolve("Products/Zhuangzi/product.json").absolutePath,
        "--release", "--release-platform", "google-play")
}

tasks.matching { it.name == "preDebugBuild" }.configureEach {
    dependsOn(validateZhuangziProduct)
}
tasks.matching { it.name == "preReleaseBuild" }.configureEach {
    dependsOn(validateZhuangziReleaseProduct)
}

dependencies {
    implementation(dependencies.project(":core:contracts"))
    implementation(dependencies.project(":core:purchases"))
    implementation(dependencies.project(":core:platform"))
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)

    val composeBom = platform(libs.androidx.compose.bom)
    implementation(composeBom)
    androidTestImplementation(composeBom)
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.foundation)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.material.icons)
    implementation(libs.androidx.compose.ui.tooling.preview)
    debugImplementation(libs.androidx.compose.ui.tooling)
    debugImplementation(libs.androidx.compose.ui.test.manifest)

    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    androidTestImplementation(libs.androidx.test.runner)
    androidTestImplementation(libs.androidx.test.ext.junit)
    // Compose's transitive Espresso may predate the API 37 InputManager fix.
    androidTestImplementation(libs.androidx.test.espresso.core)
}
