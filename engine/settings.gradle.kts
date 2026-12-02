pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "imaginarium-engine"
include(":imaginarium")
include(":sample")
include(":benchcore")
include(":dialogue-core")
include(":spike-vad")
include(":spike-llm-android")
include(":spike-stt-android")
include(":spike-tts-android")
include(":pipeline-llm-native")
include(":pipeline-stt-native")
include(":pipeline-tts-native")
include(":spike-pipeline-android")
include(":orchestrator")
include(":mind-learner")
