// Native whisper.cpp bridge for the conversation pipeline (code from spike-stt-android, see the LLM module).
plugins {
    id("com.android.library")
    id("org.jetbrains.kotlin.android")
}

// ABIs of the native libraries. Phones use arm64-v8a (the default). The CI emulator job passes
// -Pimaginarium.abis=x86_64 so the same code runs on an x86_64 emulator; never a measurement.
val imaginariumAbis: List<String> =
    (findProperty("imaginarium.abis") as String? ?: "arm64-v8a").split(",").map { it.trim() }

android {
    namespace = "dev.imaginarium.pipeline.stt"
    compileSdk = 35
    ndkVersion = "27.2.12479018"

    defaultConfig {
        minSdk = 26
        ndk {
            abiFilters += imaginariumAbis
        }
    }

    externalNativeBuild {
        cmake {
            path = file("../spike-stt-android/src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    sourceSets {
        getByName("main") {
            java.srcDir("../spike-stt-android/src/main/kotlin/dev/imaginarium/spike/stt")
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
