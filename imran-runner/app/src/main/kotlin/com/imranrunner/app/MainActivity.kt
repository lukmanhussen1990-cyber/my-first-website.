package com.imranrunner.app

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.imranrunner.app.ui.components.OverlayHost
import com.imranrunner.app.ui.nav.AppNav
import com.imranrunner.app.ui.theme.AppTheme

class MainActivity : ComponentActivity() {
    private var opening by mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        val app = (application as ImranRunnerApp).container
        // The logo stays until it is known whether the welcome page or the dashboard comes next.
        installSplashScreen().setKeepOnScreenCondition { app.settings.user.value == null }
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(SystemBarStyle.dark(Color.TRANSPARENT), SystemBarStyle.dark(Color.TRANSPARENT))
        if (savedInstanceState == null) opening = destination(intent)
        setContent {
            val user by app.settings.user.collectAsStateWithLifecycle()
            val u = user ?: return@setContent
            LaunchedEffect(u.settings.privacy.hideFromScreenshots) {
                if (u.settings.privacy.hideFromScreenshots) window.addFlags(WindowManager.LayoutParams.FLAG_SECURE) else window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
            }
            AppTheme { OverlayHost { AppNav(app, u.settings.onboarded, opening) { opening = null } } }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        opening = destination(intent)
    }

    private fun destination(intent: Intent?) = intent?.action?.takeIf { it in setOf(OPEN_RUN, OPEN_ACHIEVEMENTS, OPEN_HOME, OPEN_STATS) }

    companion object {
        const val OPEN_RUN = "com.imranrunner.app.OPEN_RUN"
        const val OPEN_ACHIEVEMENTS = "com.imranrunner.app.OPEN_ACHIEVEMENTS"
        const val OPEN_HOME = "com.imranrunner.app.OPEN_HOME"
        const val OPEN_STATS = "com.imranrunner.app.OPEN_STATS"
    }
}
