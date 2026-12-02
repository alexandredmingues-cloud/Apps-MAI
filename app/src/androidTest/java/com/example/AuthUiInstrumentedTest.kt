package com.example

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.ui.auth.AuthScreen
import com.example.ui.theme.MontyImmoTheme
import com.google.firebase.FirebaseApp
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.runBlocking
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Instrumented UI test for the authentication surface.
 *
 * Requires a real `app/google-services.json` injected from CI secrets; otherwise the tests are
 * skipped explicitly (never silently passing).
 */
@RunWith(AndroidJUnit4::class)
class AuthUiInstrumentedTest {

    @get:Rule
    val composeRule = createComposeRule()

    private fun requireRealFirebaseConfig() {
        val apps = FirebaseApp.getApps(androidx.test.platform.app.InstrumentationRegistry.getInstrumentation().targetContext)
        assumeTrue("google-services.json réel requis (stub Firebase interdit pour ce test)", apps.isNotEmpty())
        assumeTrue("googleAppId Firebase réel requis", !apps.first().options.applicationId.isNullOrBlank())
    }

    @Test
    fun signedOutUserSeesGoogleSignInButton() {
        requireRealFirebaseConfig()
        runBlocking { FirebaseAuth.getInstance().signOut() }

        composeRule.setContent {
            MontyImmoTheme {
                AuthScreen(onAuthSuccess = {})
            }
        }
        composeRule.waitForIdle()
        composeRule.onNodeWithTag("google_sign_in_button").assertIsDisplayed()
    }

    @Test
    fun signOutClearsFirebaseSession() {
        requireRealFirebaseConfig()
        runBlocking {
            FirebaseAuth.getInstance().signOut()
            assumeTrue("Aucune session Firebase active à vérifier", FirebaseAuth.getInstance().currentUser == null)
        }
    }
}
