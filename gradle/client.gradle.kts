import groovy.json.JsonSlurper
import org.gradle.api.tasks.SourceSetContainer
import org.gradle.api.tasks.compile.JavaCompile
import org.gradle.jvm.tasks.Jar
import java.util.Properties

val node = project.name
val matrix = JsonSlurper().parse(rootProject.file("targets.json")) as Map<*, *>
val spec = matrix[node] as Map<*, *>
val mc = node.substringBefore("-")
val loader = node.substringAfter("-")
val javaRelease = (spec["java"] as Number).toInt()
val platform = spec["platform"].toString()
val stage = rootProject.file("work/$node/input")
val manifest = stage.resolve("generated/celeritasbridge.lock")
val profiles = Properties().also { if (manifest.isFile) manifest.inputStream().use(it::load) }
    .getProperty("profiles", "").split(',').filter(String::isNotBlank)

group = "dev.glitchslayed"
version = "0.6.0"
val hookPackages = setOf("polytone","supplementaries","bitspose", "bitsmatrix", "copycats", "moreculling", "fwa", "emf", "fpscap", "etf")
val renderHooks = profiles.intersect(hookPackages)
repositories {
    mavenCentral()
    maven("https://maven.minecraftforge.net/")
    maven("https://maven.fabricmc.net/")
    maven("https://maven.neoforged.net/releases")
}
dependencies {
    if (loader == "forge") {
        val coordinate = if (mc == "1.16.5") "net.minecraftforge:forge:$mc-$platform:universal@jar"
            else "net.minecraftforge:javafmllanguage:$mc-$platform@jar"
        add("compileOnly", coordinate)
    }
    if (loader == "fabric") add("compileOnly", "net.fabricmc:fabric-loader:$platform@jar")
    if (loader == "fabric" && "emf" in profiles) add("compileOnly", "net.fabricmc:sponge-mixin:0.17.5+mixin.0.8.7")
    if (renderHooks.isNotEmpty()) add("compileOnly", "io.github.llamalad7:mixinextras-common:0.4.1")
    add("compileOnly", fileTree(stage.resolve("classpath")) { include("*.jar") })
}
configure<SourceSetContainer> {
    named("main") {
        java.srcDir(rootProject.file("platform/$loader/java"))
        if ("fastchunkgen" in profiles && node == "1.20.1-forge") java.srcDir(rootProject.file("adapters/fastchunkgen/java"))
        if ("seamless" in profiles && node == "1.21.1-neoforge") java.srcDir(rootProject.file("adapters/seamless/java"))
        if ("cwb" in profiles) java.srcDir(rootProject.file("adapters/cwb/java"))
        if ("coo" in profiles && node == "1.20.1-forge") java.srcDir(rootProject.file("adapters/coo/java"))
        if ("sspb" in profiles && node == "1.21.1-neoforge") java.srcDir(rootProject.file("adapters/sspb/java"))
        if ("native-wheels" in profiles && node == "1.21.1-neoforge") java.srcDir(rootProject.file("adapters/wheels/java"))
        renderHooks.forEach { hook ->
            java.srcDir(rootProject.file("adapters/renderhooks/java/dev/glitchslayed/celeritasbridge/renderhooks/$hook"))
        }
        resources.srcDir(stage.resolve("generated"))
    }
}
tasks.withType<JavaCompile>().configureEach {
    options.encoding = "UTF-8"
    options.release.set(javaRelease)
    options.compilerArgs.add("-proc:none")
    doFirst { check(manifest.isFile) { "Run python3 bridge.py build $node first; missing renderer lock." } }
}
tasks.named<Jar>("jar") {
    archiveFileName.set("celeritasbridge-$node-0.6.0.jar")
    destinationDirectory.set(rootProject.layout.buildDirectory.dir("verified/$node"))
    isPreserveFileTimestamps = false
    isReproducibleFileOrder = true
}
