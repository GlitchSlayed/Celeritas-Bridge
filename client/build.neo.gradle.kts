import net.neoforged.moddevgradle.dsl.NeoForgeExtension

plugins {
    java
    id("org.taumc.moddev")
}

configure<NeoForgeExtension> {
    enable { version = "21.1.268" }
}
apply(from = rootProject.file("gradle/client.gradle.kts"))
