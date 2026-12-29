import java.util.Properties
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("rust")
}

val tauriProperties = Properties().apply {
    val propFile = file("tauri.properties")
    if (propFile.exists()) {
        propFile.inputStream().use { load(it) }
    }
}

// Your own build of Ultron (.github/workflows/android.yml sets these; docs/development/rebranding.md explains them).
// Everything has a default, so a plain build stays Ultron.
fun mine(name: String, otherwise: String, shape: Regex): String {
    val v = System.getenv(name)?.trim().orEmpty().ifEmpty { otherwise }
    require(shape.matches(v)) { "$name: \"$v\" can't be used here" }
    return v
}
val appId = mine("ULTRON_APP_ID", "com.ultron.phone", Regex("[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*)+"))
val appName = mine("ULTRON_APP_NAME", "@string/app_name", Regex("@string/app_name|[^@?<>&\"'\\\\$]{1,30}"))
val releases = mine("ULTRON_REPO", "codeWithNitish01/OpenUltron", Regex("[A-Za-z0-9-]+/[A-Za-z0-9._-]+"))
val keyFile: String? = System.getenv("ULTRON_KEYSTORE")?.takeIf { it.isNotBlank() }

android {
    compileSdk = 37
    namespace = "com.ultron.phone"
    defaultConfig {
        manifestPlaceholders["usesCleartextTraffic"] = "false"
        // Only the id Android knows the app by. The namespace above stays: the Rust and Kotlin parts find each other by it.
        applicationId = appId
        manifestPlaceholders["appName"] = appName
        buildConfigField("String", "RELEASES", "\"$releases\"") // whose releases the updater trusts
        minSdk = 24
        targetSdk = 37
        versionCode = tauriProperties.getProperty("tauri.android.versionCode", "1").toInt()
        versionName = tauriProperties.getProperty("tauri.android.versionName", "1.0")
    }
    signingConfigs {
        if (keyFile != null) create("mine") {
            storeFile = file(keyFile)
            storePassword = System.getenv("ULTRON_KEYSTORE_PASSWORD")
            keyAlias = System.getenv("ULTRON_KEY_ALIAS")
            keyPassword = System.getenv("ULTRON_KEY_PASSWORD")?.ifEmpty { null } ?: System.getenv("ULTRON_KEYSTORE_PASSWORD")
        }
    }
    buildTypes {
        getByName("debug") {
            manifestPlaceholders["usesCleartextTraffic"] = "true"
            isDebuggable = true
            isJniDebuggable = true
            isMinifyEnabled = false
            packaging {
                jniLibs.keepDebugSymbols.add("*/arm64-v8a/*.so")
                jniLibs.keepDebugSymbols.add("*/armeabi-v7a/*.so")
                jniLibs.keepDebugSymbols.add("*/x86/*.so")
                jniLibs.keepDebugSymbols.add("*/x86_64/*.so")
            }
        }
        getByName("release") {
            if (keyFile != null) signingConfig = signingConfigs.getByName("mine")
            optimization {
               enable = true
            }
            proguardFiles(
                *fileTree(".") {
                  include("**/*.pro")
                  exclude("build/**")
                }.files.toTypedArray()
            )
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }
    buildFeatures {
        buildConfig = true
    }
}

kotlin {
    compilerOptions {
        jvmTarget = JvmTarget.JVM_1_8
    }
}

rust {
    rootDirRel = "../../../"
}

dependencies {
    implementation("androidx.webkit:webkit:1.14.0")
    implementation("androidx.appcompat:appcompat:1.7.1")
    implementation("androidx.activity:activity-ktx:1.10.1")
    implementation("com.google.android.material:material:1.12.0")
    implementation("androidx.lifecycle:lifecycle-process:2.10.0")
    implementation("com.google.zxing:core:3.5.3") // reads the PC's link code
    // Gemma on the phone. 0.17+ needs a newer Kotlin than this project has.
    implementation("com.google.ai.edge.litertlm:litertlm-android:0.21.0")
    // Cuts and crops videos on the phone, with Android's own encoder (CreatorPlugin.kt). Apache 2.0.
    val media3 = "1.8.0"
    implementation("androidx.media3:media3-transformer:$media3")
    implementation("androidx.media3:media3-effect:$media3")
    implementation("androidx.media3:media3-common:$media3")
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test.ext:junit:1.1.4")
    androidTestImplementation("androidx.test.espresso:espresso-core:3.5.0")
}

apply(from = file("tauri.build.gradle.kts"))
