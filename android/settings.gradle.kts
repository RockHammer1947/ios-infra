pluginManagement {
    repositories {
        maven("https://maven.aliyun.com/repository/google")
        maven("https://maven.aliyun.com/repository/gradle-plugin")
        maven("https://maven.aliyun.com/repository/central")
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        maven {
            url = uri("local-maven")
            content {
                includeGroup("com.k2fsa")
                includeGroup("com.rockhammerlabs.native")
            }
        }
        maven("https://maven.aliyun.com/repository/google")
        maven("https://maven.aliyun.com/repository/central")
        google()
        mavenCentral()
    }
}

rootProject.name = "ChangDaoAndroid"

include(":app")
include(":apps:zhuangzi")
include(":core:contracts")
include(":core:content")
include(":core:modeldelivery")
include(":core:purchases")
include(":core:platform")
