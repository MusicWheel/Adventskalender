plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "ch.reinhard.adventskalender"
    compileSdk = 35

    defaultConfig {
        applicationId = "ch.reinhard.adventskalender"
        minSdk = 26
        targetSdk = 35
        // Bei jedem GitHub-Build automatisch hochzählen, damit Updates installierbar sind.
        // Start bei 201, damit GitHub-Builds immer neuer sind als die lokal gebauten APKs.
        val runNumber = System.getenv("GITHUB_RUN_NUMBER")?.toIntOrNull() ?: 0
        versionCode = 200 + runNumber
        versionName = "1.1.$runNumber"
    }

    // Fester Signaturschlüssel: Alle Builds sind gleich signiert,
    // dadurch lassen sich neue Versionen einfach über die alte installieren.
    signingConfigs {
        create("familie") {
            storeFile = file("adventskalender.keystore")
            storePassword = "adventskalender-familie"
            keyAlias = "adventskalender"
            keyPassword = "adventskalender-familie"
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("familie")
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
