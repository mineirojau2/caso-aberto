plugins {
    id("org.jetbrains.kotlin.jvm")
}

// Pure Kotlin/JVM port of the Phase 6 on-device learner (training/caso_training/mind/policy.py and
// rl.py). No Android APIs, so it runs and is tested on the JVM. Not wired into the apps yet: the
// default config is disabled, so shipped behaviour does not change (docs/decisions/0015).
dependencies {
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")

    testImplementation(kotlin("test"))
}

tasks.test {
    useJUnitPlatform()
}
