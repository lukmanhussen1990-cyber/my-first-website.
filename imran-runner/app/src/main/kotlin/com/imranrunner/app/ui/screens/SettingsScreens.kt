package com.imranrunner.app.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.HeartSensor
import com.imranrunner.app.model.NotificationSettings
import com.imranrunner.app.model.PermissionItem
import com.imranrunner.app.model.PermissionKind
import com.imranrunner.app.model.PrivacySettings
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.AppTextField
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.Chip
import com.imranrunner.app.ui.components.ChoiceRow
import com.imranrunner.app.ui.components.ConfirmDialog
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.LinkRow
import com.imranrunner.app.ui.components.Note
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.Segmented
import com.imranrunner.app.ui.components.SettingRow
import com.imranrunner.app.ui.components.ToggleRow
import com.imranrunner.app.ui.components.WheelPicker
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.AccuracyMode
import com.imranrunner.core.voice.CoachSettings

@Composable
fun UnitsScreen(unit: UnitSystem, onUnit: (UnitSystem) -> Unit, onBack: () -> Unit) = Page("UNITS", onBack) {
    CardGroup {
        ChoiceRow("Kilometres", unit == UnitSystem.METRIC, { onUnit(UnitSystem.METRIC) }, body = "km, min/km, km/h, metres")
        RowDivider()
        ChoiceRow("Miles", unit == UnitSystem.IMPERIAL, { onUnit(UnitSystem.IMPERIAL) }, body = "mi, min/mi, mph, feet")
    }
    Explain("Everything you have recorded is shown in the new unit at once, including splits and records.")
}

@Composable
fun PermissionsScreen(items: List<PermissionItem>, onAllow: (PermissionKind) -> Unit, onSystemSettings: () -> Unit, onBack: () -> Unit) = Page("PERMISSIONS", onBack) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) { items.forEach { PermissionCard(it, onAllow) } }
    GreyButton("ALL ANDROID SETTINGS FOR THIS APP", onSystemSettings, Modifier.padding(top = 14.dp).fillMaxWidth(), minHeight = 50.dp)
    Explain("To take a permission back, use the button above. Android decides over them, not the app.")
}

@Composable
fun CoachScreen(settings: CoachSettings, unit: UnitSystem, problem: String?, onChange: (CoachSettings) -> Unit, onSample: () -> Unit, onVoiceSettings: () -> Unit, onBack: () -> Unit) = Page("VOICE COACH", onBack) {
    if (problem != null) Column(Modifier.padding(bottom = 12.dp).card(border = Palette.Warning.copy(alpha = 0.6f)).padding(14.dp)) { Note(AppIcons.Warning, problem, tint = Palette.Warning) }
    CoachPanel(settings, unit, ActivityType.RUN, onChange, onSample)
    GreyButton("VOICE AND LANGUAGE", onVoiceSettings, Modifier.padding(top = 10.dp).fillMaxWidth())
    Explain("Music gets quieter while the coach speaks and returns afterwards. The voice itself is chosen in Android's text-to-speech settings.")
}

@Composable
fun RecordingScreen(s: AppSettings, onChange: (AppSettings) -> Unit, onOpen: (ProfilePage) -> Unit, onBack: () -> Unit) = Page("RECORDING", onBack) {
    CardGroup {
        ToggleRow("Auto-pause", s.autoPause, { onChange(s.copy(autoPause = it)) }, body = "Stops the clock when you stand still, at a traffic light for example, and goes on when you do", icon = AppIcons.Pause)
        RowDivider()
        ToggleRow("Keep the screen on", s.keepScreenOn, { onChange(s.copy(keepScreenOn = it)) }, body = "While the live screen is open. Recording goes on with the screen off, too", icon = AppIcons.Sun)
    }
    GroupLabel("Countdown before the start")
    Segmented(listOf(0, 3, 5, 10), s.countdownSeconds, { onChange(s.copy(countdownSeconds = it)) }, { if (it == 0) "Off" else "$it s" })
    GroupLabel("Vibration")
    CardGroup {
        ToggleRow("Every ${s.unit.spokenSingular}", s.vibrateSplits, { onChange(s.copy(vibrateSplits = it)) }, body = "Also at half and full goal", icon = AppIcons.Vibrate)
        RowDivider()
        ToggleRow("Start, pause and lap", s.vibrateButtons, { onChange(s.copy(vibrateButtons = it)) }, icon = AppIcons.Vibrate)
    }
    GroupLabel("More")
    CardGroup {
        LinkRow("Voice coach", { onOpen(ProfilePage.COACH) }, body = s.coach.summary(), icon = AppIcons.Volume)
        RowDivider()
        LinkRow("GPS accuracy", { onOpen(ProfilePage.ACCURACY) }, body = s.accuracy.label, icon = AppIcons.Satellite)
        RowDivider()
        LinkRow("Sensors and wearables", { onOpen(ProfilePage.SENSORS) }, icon = AppIcons.HeartPulse)
    }
}

@Composable
fun AccuracyScreen(mode: AccuracyMode, onChange: (AccuracyMode) -> Unit, onBack: () -> Unit) = Page("GPS ACCURACY", onBack) {
    CardGroup {
        AccuracyMode.entries.forEachIndexed { i, m ->
            if (i > 0) RowDivider()
            ChoiceRow(m.label, m == mode, { onChange(m) }, body = m.description, icon = if (m == AccuracyMode.HIGH) AppIcons.TargetArrow else if (m == AccuracyMode.BALANCED) AppIcons.Satellite else AppIcons.Battery)
        }
    }
    Explain("The change applies from the next activity. In every mode, weak positions, sudden jumps and movement while you stand still are filtered out before they count as distance.")
}

@Composable
fun NotificationsScreen(s: NotificationSettings, allowed: Boolean, onChange: (NotificationSettings) -> Unit, onAllow: () -> Unit, onBack: () -> Unit) = Page("NOTIFICATIONS", onBack) {
    var time by remember { mutableStateOf(false) }
    if (!allowed) {
        Column(Modifier.padding(bottom = 14.dp).card(border = Palette.Warning.copy(alpha = 0.6f)).padding(14.dp)) {
            Note(AppIcons.Bell, "Android does not let IMRAN RUNNER show notifications yet, so nothing below can appear.", tint = Palette.Warning)
            BigButton("ALLOW NOTIFICATIONS", onAllow, Modifier.padding(top = 12.dp).fillMaxWidth(), minHeight = 48.dp)
        }
    }
    CardGroup {
        ToggleRow("Achievements and records", s.achievements, { onChange(s.copy(achievements = it)) }, body = "When a saved run earns something", icon = AppIcons.Medal)
        RowDivider()
        ToggleRow("Goal reached", s.goalProgress, { onChange(s.copy(goalProgress = it)) }, body = "Weekly and monthly distance", icon = AppIcons.TargetArrow)
        RowDivider()
        ToggleRow("Weekly summary", s.weeklySummary, { onChange(s.copy(weeklySummary = it)) }, body = "Sunday evening, if you were active", icon = AppIcons.BarsFilled)
        RowDivider()
        ToggleRow("Remind me to run", s.reminder, { onChange(s.copy(reminder = it)) }, body = "On the days you choose, unless you already ran", icon = AppIcons.Clock)
    }
    if (s.reminder) {
        GroupLabel("Days")
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
            listOf("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su").forEachIndexed { i, d ->
                val on = i + 1 in s.reminderDays
                Chip(d, on, { onChange(s.copy(reminderDays = if (on) s.reminderDays - (i + 1) else s.reminderDays + (i + 1))) }, Modifier.weight(1f), compact = true)
            }
        }
        CardGroup(Modifier.padding(top = 14.dp)) { LinkRow("Time", { time = true }, value = "%02d:%02d".format(s.reminderHour, s.reminderMinute), icon = AppIcons.Clock) }
    }
    Explain("The notification during a run always shows. Android requires it for recording in the background, and it holds the pause and resume buttons.")
    AppSheet(time, { time = false }, "Reminder time", scrollable = false) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            WheelPicker(24, s.reminderHour, { onChange(s.copy(reminderHour = it)) }, { "%02d".format(it) }, "Hour", Modifier.weight(1f))
            WheelPicker(12, s.reminderMinute / 5, { onChange(s.copy(reminderMinute = it * 5)) }, { "%02d".format(it * 5) }, "Minute", Modifier.weight(1f))
        }
        BigButton("DONE", { time = false }, Modifier.padding(top = 18.dp).fillMaxWidth())
    }
}

enum class HealthStatus { NOT_SUPPORTED, NEEDS_INSTALL, AVAILABLE }

@Immutable
data class SensorsState(
    val hasBluetooth: Boolean = true,
    val bluetoothOn: Boolean = true,
    val bluetoothAllowed: Boolean = false,
    val saved: HeartSensor? = null,
    val connected: Boolean = false,
    val heartRate: Int? = null,
    val batteryPercent: Int? = null,
    val scanning: Boolean = false,
    val found: List<HeartSensor> = emptyList(),
    val hasStepCounter: Boolean = false,
    val stepsAllowed: Boolean = false,
    val hasBarometer: Boolean = false,
    val health: HealthStatus = HealthStatus.NOT_SUPPORTED,
    val healthConnected: Boolean = false,
)

class SensorsActions(
    val onAllowBluetooth: () -> Unit = {},
    val onTurnOnBluetooth: () -> Unit = {},
    val onScan: () -> Unit = {},
    val onStopScan: () -> Unit = {},
    val onUse: (HeartSensor) -> Unit = {},
    val onForget: () -> Unit = {},
    val onAllowSteps: () -> Unit = {},
    val onHealth: (Boolean) -> Unit = {},
    val onInstallHealth: () -> Unit = {},
    val onBack: () -> Unit = {},
)

@Composable
fun SensorsScreen(s: SensorsState, a: SensorsActions) = Page("SENSORS", a.onBack) {
    GroupLabel("Heart rate")
    CardGroup {
        val saved = s.saved
        if (saved != null) {
            SettingRow(saved.name, body = if (s.connected) listOfNotNull("Connected", s.batteryPercent?.let { "battery $it%" }).joinToString(", ") else "Not in reach. It connects by itself when you wear it", icon = AppIcons.HeartPulse, tint = if (s.connected) Palette.Lime else Palette.Text) {
                if (s.heartRate != null) Text("${s.heartRate}", style = AppType.number(28.sp), color = Palette.Lime)
            }
            RowDivider()
            LinkRow("Forget this sensor", a.onForget, icon = AppIcons.Trash)
        } else {
            SettingRow(
                "No sensor yet",
                body = when {
                    !s.hasBluetooth -> "This phone has no Bluetooth Low Energy"
                    !s.bluetoothAllowed -> "Allow nearby devices to look for a chest strap or watch"
                    !s.bluetoothOn -> "Bluetooth is off"
                    else -> "Works with chest straps, arm bands and watches that broadcast heart rate over Bluetooth"
                },
                icon = AppIcons.Bluetooth, bodyLines = 4,
            )
        }
    }
    if (s.hasBluetooth && s.saved == null) {
        when {
            !s.bluetoothAllowed -> BigButton("ALLOW NEARBY DEVICES", a.onAllowBluetooth, Modifier.padding(top = 10.dp).fillMaxWidth(), minHeight = 50.dp)
            !s.bluetoothOn -> BigButton("TURN BLUETOOTH ON", a.onTurnOnBluetooth, Modifier.padding(top = 10.dp).fillMaxWidth(), minHeight = 50.dp)
            s.scanning -> GreyButton("STOP SEARCHING", a.onStopScan, Modifier.padding(top = 10.dp).fillMaxWidth(), minHeight = 50.dp)
            else -> BigButton("SEARCH FOR A SENSOR", a.onScan, Modifier.padding(top = 10.dp).fillMaxWidth(), icon = AppIcons.Search, minHeight = 50.dp)
        }
        if (s.scanning || s.found.isNotEmpty()) {
            CardGroup(Modifier.padding(top = 10.dp)) {
                s.found.forEachIndexed { i, f ->
                    if (i > 0) RowDivider()
                    LinkRow(f.name, { a.onUse(f) }, body = "Tap to use", icon = AppIcons.HeartPulse)
                }
                if (s.scanning) {
                    if (s.found.isNotEmpty()) RowDivider()
                    SettingRow("Searching", body = "Put the strap on. It only sends while it feels a pulse") { CircularProgressIndicator(Modifier.size(22.dp), color = Palette.Lime, strokeWidth = 2.5.dp) }
                }
            }
        }
    }
    GroupLabel("Inside this phone")
    CardGroup {
        if (s.hasStepCounter && !s.stepsAllowed) LinkRow("Step counter", a.onAllowSteps, body = "Tap to allow physical activity", icon = AppIcons.Steps)
        else SettingRow("Step counter", body = if (s.hasStepCounter) "Counts steps and cadence" else "This phone has none, so steps stay empty", icon = AppIcons.Steps) { Has(s.hasStepCounter) }
        RowDivider()
        SettingRow("Barometer", body = if (s.hasBarometer) "Measures climbs precisely" else "None. Climbs are estimated from GPS height", icon = AppIcons.Barometer) { Has(s.hasBarometer) }
    }
    GroupLabel("Health Connect")
    CardGroup {
        when (s.health) {
            HealthStatus.NOT_SUPPORTED -> SettingRow("Not available", body = "This Android version does not support Health Connect", icon = AppIcons.Heart)
            HealthStatus.NEEDS_INSTALL -> LinkRow("Install Health Connect", a.onInstallHealth, body = "A free app by Google that shares workouts between health apps", icon = AppIcons.Heart)
            HealthStatus.AVAILABLE -> ToggleRow("Send my activities", s.healthConnected, a.onHealth, body = "Saved activities also appear in Google Fit, Samsung Health and others", icon = AppIcons.Heart)
        }
    }
    Explain("Nothing is ever read from Health Connect except the heart rate your watch recorded during an activity, and only if you allow it.")
}

@Composable
private fun Has(yes: Boolean) = Icon(if (yes) AppIcons.Check else AppIcons.Minus, if (yes) "Available" else "Not available", Modifier.size(21.dp), tint = if (yes) Palette.Lime else Palette.TextDisabled)

@Immutable
data class BackupState(val last: String? = null, val activities: Int = 0, val working: String? = null)

@Composable
fun BackupScreen(s: BackupState, onBackup: () -> Unit, onRestore: () -> Unit, onBack: () -> Unit) = Page("BACKUP", onBack) {
    var asking by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxWidth().card().padding(18.dp)) {
        Icon(AppIcons.Save, null, Modifier.size(30.dp), tint = Palette.Lime)
        Text(s.last?.let { "Last backup: $it" } ?: "No backup yet", Modifier.padding(top = 12.dp), style = AppType.section)
        Text("One file with all ${s.activities} activities, their routes, your profile, photo and settings. Keep it in Google Drive or on a computer, and it also moves you to a new phone.", Modifier.padding(top = 6.dp), style = AppType.small, color = Palette.TextSecondary)
        BigButton("CREATE BACKUP", onBackup, Modifier.padding(top = 18.dp).fillMaxWidth(), icon = AppIcons.Upload, busy = s.working == "backup", enabled = s.working != "restore")
        GreyButton("RESTORE FROM A FILE", { asking = true }, Modifier.padding(top = 10.dp).fillMaxWidth(), icon = AppIcons.Download, busy = s.working == "restore", enabled = s.working != "backup")
    }
    Column(Modifier.padding(top = 14.dp).card().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Note(AppIcons.Lock, "The file is not encrypted. It contains where you run, so keep it somewhere private.")
        Note(AppIcons.Refresh, "Restoring adds what is missing. Activities that are already on this phone are not duplicated.")
    }
    ConfirmDialog(asking, "Restore a backup?", "Activities from the file are added to this phone. Your profile and settings are replaced by the ones in the file.", "CHOOSE FILE", { asking = false; onRestore() }, { asking = false }, icon = AppIcons.Download)
}

@Composable
fun PrivacyScreen(s: PrivacySettings, unit: UnitSystem, working: Boolean, onChange: (PrivacySettings) -> Unit, onExport: () -> Unit, onDeleteAll: () -> Unit, onBack: () -> Unit) = Page("PRIVACY AND DATA", onBack) {
    var deleting by remember { mutableStateOf(false) }
    var typed by remember { mutableStateOf("") }
    Column(Modifier.card().padding(16.dp)) { Note(AppIcons.ShieldCheck, "Everything is stored on this phone. There is no account, no advertising and no tracking. The app goes online only to load the map around you.", tint = Palette.Lime) }
    GroupLabel("When you share")
    CardGroup {
        ToggleRow("Hide start and finish", s.hideEnds, { onChange(s.copy(hideEnds = it)) }, body = "Cuts both ends off the route in shared pictures and GPX files, so nobody sees where you live", icon = AppIcons.EyeOff)
        RowDivider()
        ToggleRow("Show the map", s.mapInShares, { onChange(s.copy(mapInShares = it)) }, body = "Streets and place names in shared pictures", icon = AppIcons.Map)
    }
    if (s.hideEnds) {
        GroupLabel("How much to hide")
        Segmented(listOf(100, 200, 500, 1000), s.hideRadiusM, { onChange(s.copy(hideRadiusM = it)) }, { if (unit == UnitSystem.METRIC) (if (it == 1000) "1 km" else "$it m") else String.format(java.util.Locale.US, "%.2f mi", it / 1609.344) })
    }
    GroupLabel("On this phone")
    CardGroup { ToggleRow("Hide in recent apps", s.hideFromScreenshots, { onChange(s.copy(hideFromScreenshots = it)) }, body = "Also blocks screenshots", icon = AppIcons.Phone) }
    GroupLabel("Your data")
    CardGroup {
        LinkRow("Export my data", onExport, body = "A ZIP with a table of all activities, every route as GPX and your profile", icon = AppIcons.Download, enabled = !working)
        RowDivider()
        LinkRow("Delete all data", { typed = ""; deleting = true }, body = "Activities, profile, settings and stored maps", icon = AppIcons.Trash, tint = Palette.Danger, titleColor = Palette.Danger, enabled = !working)
    }
    ConfirmDialog(
        deleting, "Delete everything?", "All activities, routes, records, achievements, your profile and settings are removed from this phone. Without a backup they cannot be recovered. Type DELETE to confirm.", "DELETE ALL",
        { deleting = false; onDeleteAll() }, { deleting = false }, danger = true, icon = AppIcons.Trash, confirmEnabled = typed.trim().equals("DELETE", ignoreCase = true),
        extra = { AppTextField(typed, { typed = it }, "Type DELETE", Modifier.padding(top = 14.dp), placeholder = "DELETE", maxLength = 10) },
    )
}

@Immutable
data class Licence(val name: String, val by: String, val licence: String, val text: String)

@Composable
fun AboutScreen(version: String, licences: List<Licence>, onPremium: () -> Unit, onMapSite: () -> Unit, onBack: () -> Unit) = Page("ABOUT", onBack) {
    var open by remember { mutableStateOf<Licence?>(null) }
    var shown by remember { mutableStateOf(false) }
    CardGroup {
        SettingRow("IMRAN RUNNER", body = "Version $version", icon = AppIcons.Runner, tint = Palette.Lime)
        RowDivider()
        LinkRow("What is included", onPremium, body = "Everything, free of charge", icon = AppIcons.Crown)
        RowDivider()
        LinkRow("Map data", onMapSite, body = "© OpenFreeMap © OpenMapTiles, data from OpenStreetMap", icon = AppIcons.Globe)
    }
    GroupLabel("How the numbers are made")
    Column(Modifier.card().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Note(AppIcons.Satellite, "Distance and pace come from GPS. Positions are filtered, so standing still adds nothing, but expect a difference of about 1 to 3 percent from a measured course, more between tall buildings.")
        Note(AppIcons.Flame, "Calories are an estimate from your weight, speed and climb, and from your pulse when a sensor is connected.")
        Note(AppIcons.Heart, "This is not a medical device.")
    }
    GroupLabel("Open source licences")
    CardGroup {
        licences.forEachIndexed { i, l ->
            if (i > 0) RowDivider()
            Row(Modifier.fillMaxWidth().clickable(role = Role.Button) { open = l; shown = true }.heightIn(min = 56.dp).padding(horizontal = 16.dp, vertical = 9.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(l.name, style = AppType.rowTitle.copy(fontWeight = FontWeight.SemiBold))
                    Text(l.by, style = AppType.rowBody.copy(fontSize = 15.sp), color = Palette.TextSecondary)
                }
                Text(l.licence, Modifier.padding(start = 10.dp), style = AppType.rowBody.copy(fontSize = 15.sp), color = Palette.TextSecondary)
            }
        }
    }
    open?.let { l -> AppSheet(shown, { shown = false }, l.name) { Text(l.text, style = AppType.small.copy(fontSize = 12.sp), color = Palette.TextSecondary) } }
}

/** What the PREMIUM badge means here: nothing is for sale. */
@Composable
fun IncludedSheet(visible: Boolean, onDismiss: () -> Unit) = AppSheet(visible, onDismiss, "Premium, for everyone") { Included(onDismiss) }

@Composable
private fun ColumnScope.Included(onDismiss: () -> Unit) {
    Text("Every feature is included and free. There is no subscription, no trial and nothing to buy.", style = AppType.body, color = Palette.TextSecondary)
    Column(Modifier.padding(top = 16.dp).card().padding(16.dp), verticalArrangement = Arrangement.spacedBy(13.dp)) {
        listOf(
            "Recording offline and with the screen off", "Voice coach, laps, goals, auto-pause", "Graphs, records and achievements",
            "Heart rate straps, Health Connect", "Story pictures, GPX, backup, export",
        ).forEach { Row(verticalAlignment = Alignment.CenterVertically) { Icon(AppIcons.Check, null, Modifier.size(20.dp), tint = Palette.Lime); Text(it, Modifier.padding(start = 12.dp), style = AppType.rowTitle) } }
    }
    BigButton("GOT IT", onDismiss, Modifier.padding(top = 18.dp).fillMaxWidth())
}
