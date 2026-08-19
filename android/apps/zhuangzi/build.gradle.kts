plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.compose.compiler)
}

android {
    namespace = "com.rockhammerlabs.zhuangzi"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.rockhammerlabs.zhuangzi"
        minSdk = 26
        targetSdk = 37
        versionCode = 1
        versionName = "1.0.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
        }
    }

    buildFeatures { compose = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    sourceSets.named("main") {
        assets.directories.add("../../../Products/Zhuangzi")
        assets.directories.add("../../../RemoteModels")
    }
}

val validateZhuangziProduct = tasks.register<Exec>("validateZhuangziProduct") {
    val repositoryRoot = rootProject.projectDir.parentFile
    val releaseRequested = gradle.startParameter.taskNames.any { it.contains("release", ignoreCase = true) }
    commandLine(
        buildList {
            add("python3")
            add(repositoryRoot.resolve("scripts/validate_product_specs.py").absolutePath)
            add("--repository-root")
            add(repositoryRoot.absolutePath)
            add("--spec")
            add(repositoryRoot.resolve("Products/Zhuangzi/product.json").absolutePath)
            if (releaseRequested) add("--release")
        },
    )
}

tasks.matching { it.name == "preDebugBuild" || it.name == "preReleaseBuild" }.configureEach {
    dependsOn(validateZhuangziProduct)
}

dependencies {
    implementation(dependencies.project(":core:contracts"))
    implementation(dependencies.project(":core:purchases"))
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
}
