plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "dev.imaginarium.spike.llm"
    compileSdk = 35
    ndkVersion = "27.2.12479018"

    defaultConfig {
        applicationId = "dev.imaginarium.spike.llm"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        ndk {
            abiFilters += "arm64-v8a"
        }
    }

    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    // Fixed test key, committed on purpose, so every CI debug APK has the same signature and
    // installs over the previous one (Android refuses an update signed by a different key).
    // It signs internal test builds only; it is not a release key.
    signingConfigs {
        create("imaginariumTest") {
            storeFile = rootProject.file("ci/imaginarium-test-debug.p12")
            storePassword = "imaginarium-tts-debug"
            keyAlias = "tts-spike-debug"
            keyPassword = "imaginarium-tts-debug"
            storeType = "pkcs12"
        }
    }

    buildTypes {
        debug {
            signingConfig = signingConfigs.getByName("imaginariumTest")
        }
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.core:core:1.13.1")
}
