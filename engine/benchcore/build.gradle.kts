plugins {
    id("org.jetbrains.kotlin.jvm")
}

// Pure Kotlin bench logic shared by the sample app and the VAD spike. No Android APIs here,
// so it runs and is tested on the JVM.
dependencies {
    testImplementation("junit:junit:4.13.2")
}
