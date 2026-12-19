import groovy.json.JsonSlurper

pluginManagement {
    repositories {
        gradlePluginPortal()
        mavenCentral()
        maven("https://maven.kikugie.dev/releases")
        maven("https://maven.kikugie.dev/snapshots")
        maven("https://maven.taumc.org/releases")
        maven("https://maven.neoforged.net/releases")
        maven("https://maven.minecraftforge.net/")
        maven("https://maven.fabricmc.net/")
    }
    plugins {
        id("org.taumc.moddev") version "2.0.147-tau.2"
    }
}
plugins {
    id("dev.kikugie.stonecutter") version "0.10-alpha.9"
}
rootProject.name = "CeleritasBridge"
include("client")

val matrix = JsonSlurper().parse(file("targets.json")) as Map<*, *>
stonecutter {
    create(":client") {
        matrix.keys.map { it.toString() }.forEach { target ->
            val node = version(target, target.substringBefore("-"))
            node.buildscript = if (target.endsWith("-neoforge")) "build.neo.gradle.kts" else "build.gradle.kts"
        }
    }
}
