package com.imranrunner.app.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.imranrunner.app.model.GpsProblem
import com.imranrunner.app.model.GpsStatus
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.Metric
import com.imranrunner.app.ui.components.Note
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.SettingRow
import com.imranrunner.app.ui.components.SignalBars
import com.imranrunner.app.ui.components.VerticalRule
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.model.UnitSystem
import kotlin.math.roundToInt

/** What was checked on this phone just now. */
@Immutable
data class GpsChecks(val gps: GpsStatus, val hasPermission: Boolean, val isPrecise: Boolean, val locationOn: Boolean, val hasReceiver: Boolean, val batterySaver: Boolean = false, val mustUseSettings: Boolean = false)

class GpsHelpActions(val onAllow: () -> Unit = {}, val onAppSettings: () -> Unit = {}, val onLocationSettings: () -> Unit = {}, val onBatterySettings: () -> Unit = {}, val onBack: () -> Unit = {})

@Composable
fun GpsHelpScreen(state: GpsChecks, unit: UnitSystem, actions: GpsHelpActions) {
    val gps = state.gps
    Page("GPS SIGNAL", actions.onBack) {
        Column(Modifier.fillMaxWidth().card().padding(18.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            SignalBars(gps.signal, width = 74.dp, height = 58.dp)
            Text(
                when {
                    !state.hasReceiver -> "This device has no GPS"
                    !state.hasPermission -> "Location is not allowed"
                    !state.locationOn -> "Location is switched off"
                    !state.isPrecise -> "Only approximate location is allowed"
                    else -> gps.signal.label
                },
                Modifier.padding(top = 14.dp), style = AppType.section,
            )
            if (gps.problem == null) {
                Row(Modifier.fillMaxWidth().padding(top = 16.dp), verticalAlignment = Alignment.CenterVertically) {
                    val accuracy = gps.accuracyM?.let { unit.elevation(it).roundToInt().toString() }
                    Metric(null, accuracy?.let { "±$it" } ?: "--", unit.elevationLabel, "ACCURACY", Modifier.weight(1f))
                    VerticalRule(40.dp)
                    Metric(null, gps.satellitesUsed?.toString() ?: "--", gps.satellitesInView?.let { "of $it" }, "SATELLITES USED", Modifier.weight(1f))
                }
            }
        }
        val fix: Pair<String, () -> Unit>? = when (gps.problem) {
            GpsProblem.PERMISSION, GpsProblem.APPROXIMATE_ONLY -> if (state.mustUseSettings) "OPEN APP SETTINGS" to actions.onAppSettings else "ALLOW PRECISE LOCATION" to actions.onAllow
            GpsProblem.LOCATION_OFF -> "TURN LOCATION ON" to actions.onLocationSettings
            GpsProblem.NO_RECEIVER, null -> null
        }
        if (fix != null) BigButton(fix.first, fix.second, Modifier.padding(top = 14.dp).fillMaxWidth())
        if (state.mustUseSettings && !state.hasPermission) Explain("Android no longer shows its question here. In the settings, open Permissions, then Location, and choose \"While using the app\" with \"Use precise location\" switched on.")

        GroupLabel("This phone")
        CardGroup {
            Check("Location allowed", state.hasPermission)
            RowDivider()
            Check("Precise location", state.hasPermission && state.isPrecise)
            RowDivider()
            Check("Location switched on", state.locationOn)
            RowDivider()
            Check("GPS receiver", state.hasReceiver)
            RowDivider()
            SettingRow("Battery saver", body = if (state.batterySaver) "On. Android may stop GPS when the screen is off" else "Off", icon = AppIcons.Battery) { Mark(!state.batterySaver) }
        }
        if (state.batterySaver) GreyButton("BATTERY SETTINGS", actions.onBatterySettings, Modifier.padding(top = 10.dp).fillMaxWidth(), minHeight = 48.dp)

        GroupLabel("If the signal stays weak")
        Column(Modifier.card().padding(16.dp), verticalArrangement = Arrangement.spacedBy(13.dp)) {
            Note(AppIcons.Sun, "Go outside. Roofs and thick walls block satellites completely.")
            Note(AppIcons.Clock, "Wait up to a minute with the phone still and the sky in view. The first fix after a flight or a restart takes longest.")
            Note(AppIcons.Navigation, "Step away from tall buildings and dense trees. They reflect the signal and bend the route.")
            Note(AppIcons.Phone, "Take the phone out of a metal or magnetic case.")
            Note(AppIcons.WifiOff, "Internet is not needed. It only makes the first fix faster and loads the map.")
        }
    }
}

@Composable
private fun Check(title: String, ok: Boolean) = SettingRow(title) { Mark(ok) }

@Composable
private fun Mark(ok: Boolean) = Icon(if (ok) AppIcons.Check else AppIcons.Close, if (ok) "Yes" else "No", Modifier.size(22.dp), tint = if (ok) Palette.Lime else Palette.Danger)
