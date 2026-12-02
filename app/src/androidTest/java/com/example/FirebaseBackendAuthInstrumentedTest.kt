package com.example

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.google.firebase.FirebaseApp
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.tasks.await
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.util.concurrent.TimeUnit

/**
 * Real Firebase authentication + authenticated backend calls, executed on emulator/device.
 *
 * Instrumentation arguments (all optional; tests are skipped when absent, never silently passed):
 *   -e backendBaseUrl https://monty-saas-api.onrender.com
 *   -e firebaseTestEmail test-account@example.com
 *   -e firebaseTestPassword '***'
 *
 * The Firebase project must enable the Email/Password provider for the real auth test.
 */
@RunWith(AndroidJUnit4::class)
class FirebaseBackendAuthInstrumentedTest {

    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val context = instrumentation.targetContext
    private val args = InstrumentationRegistry.getArguments()
    private val backendBaseUrl: String =
        (args.getString("backendBaseUrl") ?: "https://monty-saas-api.onrender.com").trimEnd('/')
    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .build()

    private fun requireRealFirebaseConfig() {
        val apps = FirebaseApp.getApps(context)
        assumeTrue("google-services.json réel requis", apps.isNotEmpty())
        assumeTrue("googleAppId Firebase réel requis", !apps.first().options.applicationId.isNullOrBlank())
    }

    @Test
    fun backendHealthEndpointIsReachable() {
        assumeTrue("backendBaseUrl vide", backendBaseUrl.isNotBlank())
        val request = Request.Builder().url("$backendBaseUrl/api/v1/health").get().build()
        client.newCall(request).execute().use { response ->
            assertEquals(200, response.code)
            val json = JSONObject(response.body?.string().orEmpty())
            assertTrue(json.has("status"))
            assertTrue(json.has("database_configured"))
        }
    }

    @Test
    fun realFirebaseSignInThenAuthenticatedBackendExchangeAndMe() = runBlocking {
        requireRealFirebaseConfig()
        val email = args.getString("firebaseTestEmail")?.trim().orEmpty()
        val password = args.getString("firebaseTestPassword").orEmpty()
        assumeTrue("firebaseTestEmail/firebaseTestPassword non fournis", email.isNotBlank() && password.isNotBlank())

        val auth = FirebaseAuth.getInstance()
        auth.signOut()

        val user = auth.signInWithEmailAndPassword(email, password).await().user
        assertNotNull("Utilisateur Firebase attendu après sign-in", user)
        val idToken = user!!.getIdToken(true).await().token
        assertNotNull("ID token Firebase attendu", idToken)
        assertFalse("ID token Firebase vide", idToken.isNullOrBlank())

        val exchangeBody = JSONObject().apply {
            put("id_token", idToken)
            put("preferred_role", "BUYER")
            put("agency_id", "agency-france-reseau")
        }
        val exchangeRequest = Request.Builder()
            .url("$backendBaseUrl/api/v1/auth/firebase-exchange")
            .post(exchangeBody.toString().toRequestBody("application/json".toMediaType()))
            .build()
        val accessToken = client.newCall(exchangeRequest).execute().use { response ->
            assertEquals("Échange Firebase -> SaaS (HTTP ${response.code})", 200, response.code)
            JSONObject(response.body?.string().orEmpty()).optString("access_token")
        }
        assertFalse("JWT SaaS absent de firebase-exchange", accessToken.isBlank())

        val meRequest = Request.Builder()
            .url("$backendBaseUrl/api/v1/auth/me")
            .header("Authorization", "Bearer $accessToken")
            .get()
            .build()
        client.newCall(meRequest).execute().use { response ->
            assertEquals("Appel backend authentifié /auth/me (HTTP ${response.code})", 200, response.code)
            val json = JSONObject(response.body?.string().orEmpty())
            assertTrue("user_id attendu dans /auth/me", json.optString("user_id").isNotBlank())
        }

        auth.signOut()
        assertTrue("La déconnexion doit vider la session Firebase", auth.currentUser == null)
    }
}
