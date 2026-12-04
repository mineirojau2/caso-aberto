plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Internal use only: this APK bundles GPL-3.0 code (piper1-gpl, espeak-ng). See docs/third_party.md.
val espeakAssetsDir = layout.buildDirectory.dir("generated/espeak-assets")

android {
    namespace = "dev.imaginarium.spike.tts"
    compileSdk = 35
    ndkVersion = "27.2.12479018"

    defaultConfig {
        applicationId = "dev.imaginarium.spike.tts"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        ndk {
            abiFilters += "arm64-v8a"
        }
        externalNativeBuild {
            cmake {
                arguments += "-DPIPER_ASSET_OUT=${espeakAssetsDir.get().asFile.absolutePath}"
            }
        }
    }

    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
            version = "3.31.6"
        }
    }

    sourceSets {
        getByName("main") {
            assets.srcDir(espeakAssetsDir)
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

// The espeak-ng data is produced by the native build, so merging assets must wait for it.
tasks.matching { it.name == "mergeDebugAssets" }.configureEach {
    dependsOn("externalNativeBuildDebug")
}
tasks.matching { it.name == "mergeReleaseAssets" }.configureEach {
    dependsOn("externalNativeBuildRelease")
}

dependencies {
    implementation("androidx.core:core:1.13.1")
    // Same version as the headers and library the native build links against.
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.22.0")
}
