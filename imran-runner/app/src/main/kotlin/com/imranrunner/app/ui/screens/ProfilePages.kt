package com.imranrunner.app.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.Profile
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.AppTextField
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.Chip
import com.imranrunner.app.ui.components.ConfirmDialog
import com.imranrunner.app.ui.components.EmptyState
import com.imranrunner.app.ui.components.GoalBar
import com.imranrunner.app.ui.components.LinkRow
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.TextAction
import com.imranrunner.app.ui.components.ValueStepper
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.PlatformBackHandler
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.analysis.PersonalBests
import com.imranrunner.core.analysis.RecordEntry
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.FitnessLevel
import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.RunningGoal
import com.imranrunner.core.model.UnitSystem
import java.time.LocalDate
import kotlin.math.roundToInt

class PhotoActions(val onPick: () -> Unit = {}, val onTake: () -> Unit = {}, val onRemove: () -> Unit = {}, val canTake: Boolean = true)

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun EditProfileScreen(profile: Profile, photo: ImageBitmap?, unit: UnitSystem, currentYear: Int, photoActions: PhotoActions, onSave: (Profile) -> Unit, onBack: () -> Unit) {
    var draft by remember { mutableStateOf(profile) }
    var choosing by remember { mutableStateOf(false) }
    var leaving by remember { mutableStateOf(false) }
    val changed = draft.copy(photo = null) != profile.copy(photo = null)
    fun back() = if (changed) leaving = true else onBack()
    PlatformBackHandler(true) { back() }
    Page("EDIT PROFILE", { back() }, footer = { BigButton("SAVE", { onSave(draft.copy(name = draft.name.trim())) }, Modifier.fillMaxWidth(), enabled = changed && draft.name.isNotBlank()) }) {
        Column(Modifier.fillMaxWidth().padding(bottom = 18.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Avatar(photo, 112.dp, Modifier.clip(CircleShape).clickable(role = Role.Button, onClickLabel = "Change the photo") { choosing = true })
            TextAction("CHANGE PHOTO", { choosing = true }, Modifier.padding(top = 4.dp), style = AppType.caps.copy(fontSize = 13.sp))
        }
        AppTextField(draft.name, { draft = draft.copy(name = it) }, "Name", maxLength = 24, error = if (draft.name.isBlank()) "Please enter a name" else null, keyboard = KeyboardOptions(capitalization = KeyboardCapitalization.Words))
        Column(Modifier.padding(top = 14.dp)) { BodyFields(draft, unit, currentYear) { draft = it } }
        GroupLabel("Fitness level")
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { FitnessLevel.entries.forEach { l -> Chip(l.label, draft.level == l, { draft = draft.copy(level = l) }) } }
        GroupLabel("Running for")
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            RunningGoal.entries.forEach { g -> Chip(g.label, g in draft.goals, { draft = draft.copy(goals = if (g in draft.goals) draft.goals - g else draft.goals + g) }) }
        }
    }
    AppSheet(choosing, { choosing = false }, "Profile photo") {
        CardGroup {
            LinkRow("Choose from your pictures", { choosing = false; photoActions.onPick() }, icon = AppIcons.Image)
            if (photoActions.canTake) {
                RowDivider()
                LinkRow("Take a photo", { choosing = false; photoActions.onTake() }, icon = AppIcons.Camera)
            }
            if (photo != null) {
                RowDivider()
                LinkRow("Remove the photo", { choosing = false; photoActions.onRemove() }, icon = AppIcons.Trash, tint = Palette.Danger, titleColor = Palette.Danger)
            }
        }
        Explain("The picture is copied into the app and stays on this phone.")
    }
    ConfirmDialog(leaving, "Leave without saving?", "Your changes to the profile would be lost.", "LEAVE", { leaving = false; onBack() }, { leaving = false }, dismiss = "STAY", icon = AppIcons.Pencil)
}

/** Weekly and monthly distance goals. */
@Composable
fun GoalsScreen(weeklyM: Double, monthlyM: Double, weekDoneM: Double, monthDoneM: Double, unit: UnitSystem, onWeekly: (Double) -> Unit, onMonthly: (Double) -> Unit, onBack: () -> Unit) {
    Page("GOALS", onBack) {
        GoalEditor("This week", weeklyM, weekDoneM, unit, 1.0, if (unit == UnitSystem.METRIC) listOf(10, 20, 30, 50) else listOf(5, 10, 20, 30), onWeekly)
        GoalEditor("This month", monthlyM, monthDoneM, unit, 5.0, if (unit == UnitSystem.METRIC) listOf(50, 100, 150, 200) else listOf(30, 60, 100, 125), onMonthly, Modifier.padding(top = 14.dp))
        Explain("Weeks run from Monday to Sunday. Runs, walks and rides you save count towards both goals.", Modifier.padding(top = 6.dp))
    }
}

@Composable
private fun GoalEditor(title: String, goalM: Double, doneM: Double, unit: UnitSystem, step: Double, presets: List<Int>, onChange: (Double) -> Unit, modifier: Modifier = Modifier) {
    val units = unit.toUnits(goalM)
    fun set(v: Double) = onChange(unit.toMeters(v.coerceIn(0.0, 2_000.0)))
    Column(modifier.fillMaxWidth().card().padding(16.dp)) {
        Text(title, style = AppType.section)
        ValueStepper(
            if (goalM > 0) Formats.goalDistance(goalM, unit) else "Off", if (goalM > 0) unit.distanceLabel else null,
            { set((((units - 0.001) / step).toInt() * step)) }, { set(((units / step + 0.001).toInt() + 1) * step) }, "$title goal", Modifier.padding(vertical = 14.dp), canGoDown = goalM > 0,
        )
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
            presets.forEach { p -> Chip("$p ${unit.distanceLabel}", units.roundToInt() == p && goalM > 0, { set(p.toDouble()) }, Modifier.weight(1f), compact = true) }
        }
        if (goalM > 0) {
            Row(Modifier.padding(top = 18.dp, bottom = 8.dp)) {
                Text("${Formats.distance(doneM, unit)} ${unit.distanceLabel} done", Modifier.weight(1f), style = AppType.rowBody)
                Text("${(doneM / goalM * 100).toInt()}%", style = AppType.rowTitle)
            }
            GoalBar(doneM / goalM)
        }
    }
}

/** Every standard distance and the longest efforts, each linked to the run that set it. */
@Composable
fun RecordsScreen(bests: PersonalBests, unit: UnitSystem, today: LocalDate, dateOf: (RecordEntry) -> LocalDate, onOpen: (Long) -> Unit, onBack: () -> Unit) {
    Page("PERSONAL BESTS", onBack) {
        if (bests.isEmpty) {
            EmptyState(AppIcons.Trophy, "Your records start here", "Run at least 1 km and your fastest kilometre appears. The app looks for the best stretch inside every run, not only at whole runs.", Modifier.card())
            return@Page
        }
        GroupLabel("Fastest")
        CardGroup {
            RecordDistance.entries.forEachIndexed { i, d ->
                if (i > 0) RowDivider()
                val e = bests.fastest[d]
                RecordRow(AppIcons.Bolt, d.label, e, e?.let { Formats.duration(it.value.toLong()).removePrefix("0") }, e?.let { "${Formats.pace(it.value / d.meters, unit)} ${unit.paceLabel}" }, today, dateOf, onOpen)
            }
        }
        GroupLabel("Longest")
        CardGroup {
            RecordRow(AppIcons.Road, "Distance", bests.longestDistance, bests.longestDistance?.let { "${Formats.distance(it.value, unit)} ${unit.distanceLabel}" }, null, today, dateOf, onOpen)
            RowDivider()
            RecordRow(AppIcons.Stopwatch, "Time", bests.longestDuration, bests.longestDuration?.let { Formats.duration(it.value.toLong()) }, null, today, dateOf, onOpen)
            RowDivider()
            RecordRow(AppIcons.Mountain, "Climb", bests.mostElevation, bests.mostElevation?.let { "${Formats.elevation(it.value, unit)} ${unit.elevationLabel}" }, null, today, dateOf, onOpen)
        }
        Explain("Records come from outdoor runs. Fastest times are the best continuous stretch of that distance within any run, with stops counted in.", Modifier.padding(top = 6.dp))
    }
}

@Composable
private fun RecordRow(icon: ImageVector, name: String, entry: RecordEntry?, value: String?, detail: String?, today: LocalDate, dateOf: (RecordEntry) -> LocalDate, onOpen: (Long) -> Unit) {
    Row(
        Modifier.fillMaxWidth().then(if (entry != null) Modifier.clickable(role = Role.Button, onClickLabel = "Open the run") { onOpen(entry.runId) } else Modifier).heightIn(min = 62.dp).padding(horizontal = 16.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icon, null, Modifier.size(22.dp), tint = if (entry != null) Palette.Lime else Palette.TextDisabled)
        Column(Modifier.weight(1f).padding(start = 16.dp)) {
            Text(name, style = AppType.rowTitle)
            Text(if (entry != null) Formats.day(dateOf(entry), today) else "Not run yet", style = AppType.rowBody.copy(fontSize = 15.sp), color = Palette.TextSecondary)
        }
        if (value != null) {
            Column(horizontalAlignment = Alignment.End) {
                Text(value, style = AppType.number(23.sp))
                if (detail != null) Text(detail, Modifier.padding(top = 2.dp), style = AppType.rowBody.copy(fontSize = 14.sp), color = Palette.TextSecondary)
            }
            Icon(AppIcons.ChevronRight, null, Modifier.padding(start = 8.dp).size(19.dp), tint = Palette.TextSecondary)
        }
    }
}
