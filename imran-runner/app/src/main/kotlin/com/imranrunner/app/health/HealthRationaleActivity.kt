package com.imranrunner.app.health

import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.imranrunner.app.ui.components.Note
import com.imranrunner.app.ui.components.OverlayHost
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.screens.Page
import com.imranrunner.app.ui.theme.AppTheme

/** Android opens this from the Health Connect permission page: "why does this app want my data?" */
class HealthRationaleActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(SystemBarStyle.dark(Color.TRANSPARENT), SystemBarStyle.dark(Color.TRANSPARENT))
        setContent {
            AppTheme {
                OverlayHost {
                    Page("HEALTH DATA", { finish() }) {
                        Column(Modifier.card().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                            Note(AppIcons.Upload, "Activities that you save here are written to Health Connect with their route, distance, calories, climb, steps and heart rate, so your other health apps can show them.")
                            Note(AppIcons.HeartPulse, "Heart rate is read only for the minutes of an activity you recorded here, to show it in that activity.")
                            Note(AppIcons.ShieldCheck, "Everything stays on this phone. IMRAN RUNNER has no server, no account, no advertising, and never passes this data on.")
                            Note(AppIcons.Close, "You can switch this off at any time in the app under Profile, Sensors and wearables, or in Health Connect itself.")
                        }
                    }
                }
            }
        }
    }
}
