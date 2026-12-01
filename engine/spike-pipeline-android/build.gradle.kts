plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// First conversation pipeline: speech -> whisper -> Qwen -> Piper, all in one app process.
// Internal use only: the Piper voice and espeak-ng are GPL-3.0 (see docs/third_party.md).
android {
    namespace = "dev.imaginarium.spike.pipeline"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.imaginarium.spike.pipeline"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        ndk {
            abiFilters += "arm64-v8a"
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
    implementation(project(":pipeline-llm-native"))
    implementation(project(":pipeline-stt-native"))
    implementation(project(":pipeline-tts-native"))
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.22.0")
}
