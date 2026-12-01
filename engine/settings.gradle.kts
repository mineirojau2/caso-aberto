// Gradle build for the engine's pure-Kotlin modules. Android modules are added later.
pluginManagement {
    repositories {
        gradlePluginPortal()
        mavenCentral()
    }
}

rootProject.name = "caso-aberto-engine"

include(":orchestrator")
