// Native Piper bridge for the conversation pipeline. INTERNAL USE ONLY: piper1-gpl and espeak-ng are
// GPL-3.0; see docs/third_party.md. Same CMake and Kotlin as spike-tts-android, plus the espeak data assets.
plugins {
    id("com.android.library")
    id("org.jetbrains.kotlin.android")
}

val espeakAssetsDir = layout.buildDirectory.dir("generated/espeak-assets")

android {
    namespace = "dev.imaginarium.pipeline.tts"
    compileSdk = 35
    ndkVersion = "27.2.12479018"

    defaultConfig {
        minSdk = 26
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
            path = file("../spike-tts-android/src/main/cpp/CMakeLists.txt")
            version = "3.31.6"
        }
    }

    sourceSets {
        getByName("main") {
            java.srcDir("../spike-tts-android/src/main/kotlin/dev/imaginarium/spike/tts")
            assets.srcDir(espeakAssetsDir)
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

// The espeak-ng data is produced by the native build. A library packs its assets into the AAR in
// packageDebugAssets / packageReleaseAssets, so those must wait for the native build.
tasks.matching { it.name == "packageDebugAssets" || it.name == "generateDebugAssets" }.configureEach {
    dependsOn("externalNativeBuildDebug")
}
tasks.matching { it.name == "packageReleaseAssets" || it.name == "generateReleaseAssets" }.configureEach {
    dependsOn("externalNativeBuildRelease")
}

dependencies {
    implementation("androidx.core:core:1.13.1")
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.22.0")
}
