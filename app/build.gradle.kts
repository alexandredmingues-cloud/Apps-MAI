import com.google.gms.googleservices.GoogleServicesPlugin.MissingGoogleServicesStrategy

plugins {
  alias(libs.plugins.android.application)
  alias(libs.plugins.kotlin.compose)
  alias(libs.plugins.google.devtools.ksp)
  alias(libs.plugins.secrets)
  alias(libs.plugins.google.services)
}

// --- Garde Firebase : un build Release ne doit jamais utiliser le stub (sans google-services.json).
val releaseRequested = gradle.startParameter.taskNames.any { it.contains("release", ignoreCase = true) }
val googleServicesFile = file("google-services.json")

fun requireRealFirebaseConfig() {
  if (!googleServicesFile.isFile) {
    throw GradleException(
      "Build Release refusée : app/google-services.json est absent (stub Firebase interdit). " +
        "Injectez-le via le secret GitHub Actions GOOGLE_SERVICES_JSON_BASE64 (voir docs/FIREBASE_SETUP.md)."
    )
  }
  val content = googleServicesFile.readText()
  val stubMarkers = listOf("monty-ci-stub", "AIzaSyCI-STUB-NOT-A-REAL-KEY", "1:000000000000:android:")
  if (stubMarkers.any(content::contains)) {
    throw GradleException(
      "Build Release refusée : app/google-services.json contient le stub CI. " +
        "Injectez la configuration Firebase réelle via GOOGLE_SERVICES_JSON_BASE64."
    )
  }
  if (!content.contains("\"client_type\"") || !Regex("\"client_type\"\\s*:\\s*3").containsMatchIn(content)) {
    throw GradleException(
      "Build Release refusée : google-services.json ne contient pas de client OAuth Web " +
        "(client_type=3), requis par Google Sign-In Credential Manager."
    )
  }
}

if (releaseRequested) {
  requireRealFirebaseConfig()
}

android {
  namespace = "com.example"
  compileSdk { version = release(36) { minorApiLevel = 1 } }

  defaultConfig {
    applicationId = "com.aistudio.montyimmo.kxmpzq"
    minSdk = 24
    targetSdk = 36
    versionCode = 1
    versionName = "1.0"

    testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
  }

  // Clés strictement séparées : debug (local), test (CI/staging), release (production).
  // Ne jamais générer ni remplacer la clé release automatiquement.
  signingConfigs {
    create("release") {
      val keystorePath = System.getenv("KEYSTORE_PATH") ?: "${rootDir}/my-upload-key.jks"
      storeFile = file(keystorePath)
      storePassword = System.getenv("STORE_PASSWORD")
      keyAlias = System.getenv("KEY_ALIAS") ?: "upload"
      keyPassword = System.getenv("KEY_PASSWORD")
    }
    create("test") {
      val testKeystorePath = System.getenv("TEST_KEYSTORE_PATH") ?: "${rootDir}/test-keystore.jks"
      storeFile = file(testKeystorePath)
      storePassword = System.getenv("TEST_STORE_PASSWORD")
      keyAlias = System.getenv("TEST_KEY_ALIAS") ?: "montytest"
      keyPassword = System.getenv("TEST_KEY_PASSWORD")
    }
  }

  if (releaseRequested) {
    val releaseStore = signingConfigs.getByName("release").storeFile
    if (releaseStore == null || !releaseStore.exists()) {
      throw GradleException(
        "Build Release refusée : keystore de production introuvable (${releaseStore ?: "null"}). " +
          "Fournissez KEYSTORE_PATH/STORE_PASSWORD/KEY_ALIAS/KEY_PASSWORD. " +
          "Ne jamais générer ni remplacer la clé de production sans preuve et plan de migration."
      )
    }
  }

  buildTypes {
    release {
      isCrunchPngs = false
      isMinifyEnabled = true
      isShrinkResources = true
      proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
      // Do not remove or modify this signingConfig assignment. It is necessary for Android apps in
      // AI Studio.
      signingConfig = signingConfigs.getByName("release")
    }
    debug {
      // AGP génère et signe avec ~/.android/debug.keystore (clé locale, distincte de test/release).
      signingConfig = signingConfigs.getByName("debug")
    }
    create("staging") {
      initWith(getByName("release"))
      signingConfig = signingConfigs.getByName("test")
      applicationIdSuffix = ".staging"
      versionNameSuffix = "-staging"
      matchingFallbacks += listOf("release")
    }
  }
  compileOptions {
    sourceCompatibility = JavaVersion.VERSION_11
    targetCompatibility = JavaVersion.VERSION_11
  }
  buildFeatures {
    compose = true
    buildConfig = true
  }
  testOptions { unitTests { isIncludeAndroidResources = true } }
  dependenciesInfo {
    includeInApk = false
    includeInBundle = true
  }
}

// Configure the Secrets Gradle Plugin to use .env and .env.example files
// to match the convention used in Web projects.
secrets {
  propertiesFileName = ".env"
  defaultPropertiesFileName = ".env.example"
  ignoreList.add("FIREBASE_APPCHECK_DEBUG_TOKEN")
}

googleServices {
  // Release : échec si google-services.json manquant. Debug/staging : simple avertissement.
  missingGoogleServicesStrategy =
    if (releaseRequested) MissingGoogleServicesStrategy.ERROR else MissingGoogleServicesStrategy.WARN
}

tasks.register("verifyFirebaseProdConfig") {
  group = "verification"
  description = "Échoue si une build Release utiliserait le stub Firebase (sans google-services.json)."
  doLast { requireRealFirebaseConfig() }
}

// Some unused dependencies are commented out below instead of being removed.
// This makes it easy to add them back in the future if needed.
dependencies {
  implementation(platform(libs.androidx.compose.bom))
  implementation(platform(libs.firebase.bom))
  // implementation(libs.accompanist.permissions)
  implementation(libs.androidx.activity.compose)
  // implementation(libs.androidx.camera.camera2)
  // implementation(libs.androidx.camera.core)
  // implementation(libs.androidx.camera.lifecycle)
  // implementation(libs.androidx.camera.view)
  implementation(libs.androidx.compose.material.icons.core)
  implementation(libs.androidx.compose.material.icons.extended)
  implementation(libs.androidx.compose.material3)
  implementation(libs.androidx.compose.ui)
  implementation(libs.androidx.compose.ui.graphics)
  implementation(libs.androidx.compose.ui.tooling.preview)
  implementation(libs.androidx.core.ktx)
  // implementation(libs.androidx.datastore.preferences)
  implementation(libs.androidx.lifecycle.runtime.compose)
  implementation(libs.androidx.lifecycle.runtime.ktx)
  implementation(libs.androidx.lifecycle.viewmodel.compose)
  // implementation(libs.androidx.navigation.compose)
  implementation(libs.androidx.room.ktx)
  implementation(libs.androidx.room.runtime)
  // implementation(libs.coil.compose)
  implementation(libs.converter.moshi)
  implementation(libs.firebase.ai)
  // Uncomment to use Firestore:
  implementation(libs.firebase.firestore)

  // Uncomment ALL FOUR of the following dependencies together to use Firebase Auth and Google
  // Sign-In via Credential Manager:
  implementation(libs.firebase.auth)
  implementation(libs.androidx.credentials)
  implementation(libs.androidx.credentials.play.services)
  implementation(libs.googleid)
  implementation(libs.firebase.appcheck.recaptcha)
  implementation(libs.firebase.appcheck.debug)
  implementation(libs.kotlinx.coroutines.android)
  implementation(libs.kotlinx.coroutines.core)
  implementation(libs.logging.interceptor)
  implementation(libs.moshi.kotlin)
  implementation(libs.okhttp)
  // implementation(libs.play.services.location)
  implementation(libs.retrofit)
  testImplementation(libs.androidx.compose.ui.test.junit4)
  testImplementation(libs.androidx.core)
  testImplementation(libs.androidx.junit)
  testImplementation(libs.junit)
  testImplementation(libs.kotlinx.coroutines.test)
  testImplementation(libs.robolectric)
  androidTestImplementation(platform(libs.androidx.compose.bom))
  androidTestImplementation(libs.androidx.compose.ui.test.junit4)
  androidTestImplementation(libs.androidx.espresso.core)
  androidTestImplementation(libs.androidx.junit)
  androidTestImplementation(libs.androidx.runner)
  debugImplementation(libs.androidx.compose.ui.test.manifest)
  debugImplementation(libs.androidx.compose.ui.tooling)
  "ksp"(libs.androidx.room.compiler)
  "ksp"(libs.moshi.kotlin.codegen)
}
