package com.imranrunner.app.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.Profile
import com.imranrunner.app.ui.components.BarIcon
import com.imranrunner.app.ui.components.BrandHeader
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.GoalBar
import com.imranrunner.app.ui.components.LinkRow
import com.imranrunner.app.ui.components.Metric
import com.imranrunner.app.ui.components.PremiumPill
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.ScreenPadding
import com.imranrunner.app.ui.components.SectionTitle
import com.imranrunner.app.ui.components.ToggleRow
import com.imranrunner.app.ui.components.VerticalRule
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.analysis.AchievementState
import com.imranrunner.core.analysis.PeriodSummary
import com.imranrunner.core.analysis.PersonalBests
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.UnitSystem
import java.time.LocalDate

@Immutable
data class ProfileState(
    val profile: Profile = Profile(),
    val photo: ImageBitmap? = null,
    val settings: AppSettings = AppSettings(),
    val since: LocalDate = LocalDate.now(),
    val lifetime: PeriodSummary = PeriodSummary(),
    val month: PeriodSummary = PeriodSummary(),
    val bests: PersonalBests = PersonalBests(),
    val achievements: List<AchievementState> = emptyList(),
    /** What the phone currently allows, in words. */
    val permissions: String = "",
    val sensors: String = "",
    val backup: String = "",
)

enum class ProfilePage { EDIT, GOALS, RECORDS, ACHIEVEMENTS, UNITS, PERMISSIONS, COACH, RECORDING, ACCURACY, NOTIFICATIONS, SENSORS, BACKUP, PRIVACY, ABOUT }

@Composable
fun ProfileScreen(state: ProfileState, onOpen: (ProfilePage) -> Unit, onCoach: (Boolean) -> Unit, onPremium: () -> Unit) {
    val unit = state.settings.unit
    Column(Modifier.fillMaxSize().background(Palette.Background).topInset(), horizontalAlignment = Alignment.CenterHorizontally) {
        Column(Modifier.widthIn(max = 640.dp).fillMaxSize()) {
            BrandHeader(onPremium)
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = ScreenPadding + 2.dp)) {
                Who(state, onOpen, onPremium)
                SectionTitle("Lifetime Stats", Modifier.padding(top = 12.dp, bottom = 6.dp))
                Row(Modifier.fillMaxWidth().card().padding(vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {
                    val s = state.lifetime
                    Metric(AppIcons.Road, Formats.totalDistance(s.distanceM, unit), unit.distanceLabel, "DISTANCE", Modifier.weight(1f), valueSize = 26.sp, iconSize = 21.dp)
                    VerticalRule(60.dp)
                    Metric(AppIcons.Stopwatch, Formats.duration(s.movingMs), null, "TIME", Modifier.weight(1f), valueSize = 26.sp, iconSize = 21.dp)
                    VerticalRule(60.dp)
                    Metric(AppIcons.Shoe, s.count.toString(), null, "RUNS", Modifier.weight(1f), valueSize = 26.sp, iconSize = 21.dp)
                }
                SectionTitle("Goal", Modifier.padding(top = 18.dp, bottom = 6.dp))
                MonthGoal(state) { onOpen(ProfilePage.GOALS) }
                CardGroup(Modifier.padding(top = 12.dp)) {
                    LinkRow("Personal bests", { onOpen(ProfilePage.RECORDS) }, body = bestLine(state.bests, unit), icon = AppIcons.Trophy, bodyLines = 1)
                    RowDivider()
                    val done = state.achievements.count { it.isUnlocked }
                    LinkRow("Achievements", { onOpen(ProfilePage.ACHIEVEMENTS) }, body = "$done of ${state.achievements.size} earned", icon = AppIcons.Medal)
                }
                SectionTitle("Settings", Modifier.padding(top = 18.dp, bottom = 6.dp))
                CardGroup {
                    val coach = state.settings.coach
                    LinkRow("Units", { onOpen(ProfilePage.UNITS) }, body = if (unit == UnitSystem.METRIC) "Kilometers (km), Pace (min/km)" else "Miles (mi), Pace (min/mi)", icon = AppIcons.Sliders)
                    RowDivider()
                    LinkRow("Permissions", { onOpen(ProfilePage.PERMISSIONS) }, body = state.permissions.ifEmpty { "Location, Physical activity" }, icon = AppIcons.ShieldCheck)
                    RowDivider()
                    ToggleRow("Audio cues", coach.enabled, onCoach, body = if (coach.enabled) coach.summary() else "Off", icon = AppIcons.Volume)
                }
                CardGroup(Modifier.padding(top = 12.dp)) {
                    LinkRow("Voice coach", { onOpen(ProfilePage.COACH) }, body = "How often it speaks and what it says", icon = AppIcons.Speech)
                    RowDivider()
                    LinkRow("Recording", { onOpen(ProfilePage.RECORDING) }, body = "Auto-pause ${if (state.settings.autoPause) "on" else "off"}, countdown, vibration", icon = AppIcons.Stopwatch)
                    RowDivider()
                    LinkRow("GPS accuracy", { onOpen(ProfilePage.ACCURACY) }, body = state.settings.accuracy.label, icon = AppIcons.Satellite)
                    RowDivider()
                    LinkRow("Sensors and wearables", { onOpen(ProfilePage.SENSORS) }, body = state.sensors.ifEmpty { "Heart rate straps, Health Connect" }, icon = AppIcons.Watch)
                    RowDivider()
                    LinkRow("Notifications", { onOpen(ProfilePage.NOTIFICATIONS) }, body = "Reminders, weekly summary, achievements", icon = AppIcons.Bell)
                }
                CardGroup(Modifier.padding(top = 12.dp)) {
                    LinkRow("Backup and restore", { onOpen(ProfilePage.BACKUP) }, body = state.backup.ifEmpty { "Keep a copy of everything" }, icon = AppIcons.Save)
                    RowDivider()
                    LinkRow("Privacy and data", { onOpen(ProfilePage.PRIVACY) }, body = "Hide home, export, delete all data", icon = AppIcons.Lock)
                    RowDivider()
                    LinkRow("About", { onOpen(ProfilePage.ABOUT) }, body = "Version, map data, licences", icon = AppIcons.Info)
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}

@Composable
private fun Who(state: ProfileState, onOpen: (ProfilePage) -> Unit, onPremium: () -> Unit) {
    Row(Modifier.fillMaxWidth().padding(top = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Avatar(state.photo, 112.dp, Modifier.clip(CircleShape).clickable(role = Role.Button, onClickLabel = "Change the photo") { onOpen(ProfilePage.EDIT) })
        Column(Modifier.weight(1f).padding(start = 16.dp)) {
            Text(state.profile.name.ifBlank { "Runner" }, style = AppType.screenTitle, maxLines = 1, overflow = TextOverflow.Ellipsis)
            PremiumPill(onPremium, large = true)
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(AppIcons.Runner, null, Modifier.size(18.dp), tint = Palette.Lime)
                Text("Runner since ${Formats.shortMonth(state.since)}", Modifier.padding(start = 7.dp), style = AppType.rowBody.copy(fontSize = 15.sp), maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
        }
        BarIcon(AppIcons.Pencil, "Edit profile", { onOpen(ProfilePage.EDIT) }, Modifier.align(Alignment.Top), size = 20.dp)
    }
}

/** The runner's own photo, or the app's runner. Never a stand-in face. */
@Composable
fun Avatar(photo: ImageBitmap?, size: Dp, modifier: Modifier = Modifier) {
    Box(modifier.size(size).clip(CircleShape).background(Palette.CardRaised).border(2.5.dp, Palette.Lime, CircleShape).semantics { contentDescription = "Profile photo" }, contentAlignment = Alignment.Center) {
        if (photo != null) Image(photo, null, Modifier.fillMaxSize().padding(2.5.dp).clip(CircleShape), contentScale = ContentScale.Crop)
        else Icon(AppIcons.Runner, null, Modifier.size(size * 0.52f), tint = Palette.Lime)
    }
}

@Composable
private fun MonthGoal(state: ProfileState, onClick: () -> Unit) {
    val unit = state.settings.unit
    val goal = state.settings.monthlyGoalM
    val done = state.month.distanceM
    Column(Modifier.fillMaxWidth().card().clickable(role = Role.Button, onClickLabel = "Change goals", onClick = onClick).padding(horizontal = 14.dp, vertical = 12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(AppIcons.TargetArrow, null, Modifier.size(23.dp), tint = Palette.Lime)
            Text(
                if (goal <= 0) "Set a monthly goal" else if (done >= goal) "Goal reached: ${Formats.goalDistance(goal, unit)} ${unit.distanceLabel} this month" else "Run ${Formats.goalDistance(goal, unit)} ${unit.distanceLabel} this month",
                Modifier.weight(1f).padding(start = 12.dp), style = AppType.rowTitle,
            )
            Icon(AppIcons.ChevronRight, null, Modifier.size(22.dp))
        }
        if (goal > 0) {
            Row(Modifier.padding(top = 11.dp, bottom = 7.dp)) {
                Text(Formats.distance(done, unit), style = AppType.rowBody.copy(fontWeight = FontWeight.Bold))
                Text(" / ${Formats.distance(goal, unit)} ${unit.distanceLabel}", Modifier.weight(1f), style = AppType.rowBody)
                Text("${(done / goal * 100).toInt()}%", style = AppType.rowBody.copy(fontWeight = FontWeight.SemiBold))
            }
            GoalBar(done / goal)
        }
    }
}

private fun bestLine(bests: PersonalBests, unit: UnitSystem): String {
    if (bests.isEmpty) return "Set by your first run"
    return listOfNotNull(
        bests.fastest[RecordDistance.ONE_KM]?.let { "1 km ${Formats.duration(it.value.toLong()).removePrefix("0")}" },
        bests.fastest[RecordDistance.FIVE_KM]?.let { "5 km ${Formats.duration(it.value.toLong())}" },
        bests.longestDistance?.let { "Longest ${Formats.distance(it.value, unit)} ${unit.distanceLabel}" },
    ).joinToString(", ")
}
