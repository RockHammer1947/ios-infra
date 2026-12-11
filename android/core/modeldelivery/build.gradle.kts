plugins {
    alias(libs.plugins.android.library)
    alias(libs.plugins.kotlin.serialization)
}

android {
    namespace = "com.rockhammerlabs.classics.modeldelivery"
    compileSdk = 37
    defaultConfig { minSdk = 26 }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(dependencies.project(":core:contracts"))
    implementation(libs.kotlinx.serialization.json)
    testImplementation(libs.junit)
}
