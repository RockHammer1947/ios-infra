plugins {
    alias(libs.plugins.android.library)
}

android {
    namespace = "com.rockhammerlabs.classics.purchases"
    compileSdk = 37
    defaultConfig { minSdk = 26 }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(libs.google.play.billing)
    implementation(libs.kotlinx.coroutines.android)
    testImplementation(libs.junit)
}
