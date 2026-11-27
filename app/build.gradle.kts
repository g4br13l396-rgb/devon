plugins { id("com.android.application") }

android {
    namespace = "com.personal.devonwatchface"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.personal.devonwatchface"
        minSdk = 33
        targetSdk = 34
        versionCode = 3
        versionName = "1.2"
    }
    // Chiave di firma fissa nel repository: gli aggiornamenti si installano senza disinstallare
    signingConfigs {
        getByName("debug") {
            storeFile = file("debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }
    buildTypes { release { isMinifyEnabled = false } }
}
