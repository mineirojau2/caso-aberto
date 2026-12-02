plugins {
    id("org.jetbrains.kotlin.jvm")
    id("org.jetbrains.kotlin.plugin.serialization") version "2.0.21"
}

// Pure Kotlin port of the Phase 4 text loop (training/caso_training/dialogue). No Android APIs,
// so it runs and is tested on the JVM. The sample app depends on it.
dependencies {
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")
    testImplementation("junit:junit:4.13.2")
}
