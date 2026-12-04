plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// First conversation pipeline: speech -> whisper -> Qwen -> Piper, all in one app process.
// Internal use only: the Piper voice and espeak-ng are GPL-3.0 (see docs/third_party.md).
// ABIs of the native libraries. Phones use arm64-v8a (the default). The CI emulator job passes
// -Pimaginarium.abis=x86_64 so the same code runs on an x86_64 emulator; never a measurement.
val imaginariumAbis: List<String> =
    (findProperty("imaginarium.abis") as String? ?: "arm64-v8a").split(",").map { it.trim() }

android {
    namespace = "dev.imaginarium.spike.pipeline"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.imaginarium.spike.pipeline"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        ndk {
            abiFilters += imaginariumAbis
        }
    }

    // Same fixed internal test key as the spikes, so CI debug builds install over each other.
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
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test:core:1.6.1")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("junit:junit:4.13.2")
    implementation(project(":pipeline-llm-native"))
    implementation(project(":pipeline-stt-native"))
    implementation(project(":pipeline-tts-native"))
    implementation(project(":orchestrator"))
    implementation(project(":dialogue-core"))
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.22.0")
}
