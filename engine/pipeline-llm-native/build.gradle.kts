// Native llama.cpp bridge for the conversation pipeline. The C++ and the Kotlin bridge come from
// the spike modules, so the pipeline runs exactly the code that was measured there. Built as its own
// library (own .so, own ggml copy), so it does not share symbols with the whisper library.
plugins {
    id("com.android.library")
    id("org.jetbrains.kotlin.android")
}

// ABIs of the native libraries. Phones use arm64-v8a (the default). The CI emulator job passes
// -Pimaginarium.abis=x86_64 so the same code runs on an x86_64 emulator; never a measurement.
val imaginariumAbis: List<String> =
    (findProperty("imaginarium.abis") as String? ?: "arm64-v8a").split(",").map { it.trim() }

android {
    namespace = "dev.imaginarium.pipeline.llm"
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
            path = file("../spike-llm-android/src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    sourceSets {
        getByName("main") {
            java.srcDir("../spike-llm-android/src/main/kotlin/dev/imaginarium/spike/llm")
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
