package com.imranrunner.app.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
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
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.MapLayers
import com.imranrunner.app.model.MapLook
import com.imranrunner.app.model.MusicApp
import com.imranrunner.app.model.MusicState
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.Chip
import com.imranrunner.app.ui.components.ChoiceCard
import com.imranrunner.app.ui.components.CircleButton
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.Note
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.Segmented
import com.imranrunner.app.ui.components.ToggleRow
import com.imranrunner.app.ui.components.ValueStepper
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.GoalType
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.voice.CoachInterval
import com.imranrunner.core.voice.CoachSettings
import kotlin.math.roundToInt

/** "Open goal", "5 km", "30 min", "300 kcal". */
fun goalLabel(goal: RunGoal, unit: UnitSystem): String = when {
    goal.isOpen -> GoalType.OPEN.label
    goal.type == GoalType.DISTANCE -> "Distance goal, ${Formats.goalDistance(goal.value, unit)} ${unit.distanceLabel}"
    goal.type == GoalType.DURATION -> "Duration goal, ${minutes(goal.value)}"
    else -> "Calorie goal, ${goal.value.roundToInt()} kcal"
}

private fun minutes(seconds: Double): String {
    val m = (seconds / 60).roundToInt()
    return if (m < 60) "$m min" else if (m % 60 == 0) "${m / 60} h" else "${m / 60} h ${m % 60} min"
}

@Composable
fun GoalPicker(goal: RunGoal, unit: UnitSystem, onDone: (RunGoal) -> Unit) {
    var type by remember { mutableStateOf(goal.type) }
    // Each type keeps its own value while the runner compares them.
    var distance by remember { mutableStateOf(if (goal.type == GoalType.DISTANCE && !goal.isOpen) goal.value else unit.toMeters(if (unit == UnitSystem.METRIC) 5.0 else 3.0)) }
    var duration by remember { mutableStateOf(if (goal.type == GoalType.DURATION && !goal.isOpen) goal.value else 1_800.0) }
    var calories by remember { mutableStateOf(if (goal.type == GoalType.CALORIES && !goal.isOpen) goal.value else 300.0) }
    Segmented(GoalType.entries, type, { type = it }, { if (it == GoalType.OPEN) "Open" else if (it == GoalType.DISTANCE) "Distance" else if (it == GoalType.DURATION) "Time" else "Calories" })
    Box(Modifier.padding(top = 18.dp).fillMaxWidth().heightIn(min = 124.dp), contentAlignment = Alignment.Center) {
        when (type) {
            GoalType.OPEN -> Text("Run as far and as long as you like. The voice coach still reports your progress.", style = AppType.body, color = Palette.TextSecondary)
            GoalType.DISTANCE -> Picker(
                Formats.goalDistance(distance, unit), unit.distanceLabel, "distance",
                { distance = unit.toMeters(((unit.toUnits(distance) - 0.5) * 2).roundToInt() / 2.0).coerceAtLeast(unit.toMeters(0.5)) },
                { distance = unit.toMeters(((unit.toUnits(distance) + 0.5) * 2).roundToInt() / 2.0).coerceAtMost(unit.toMeters(200.0)) },
                (if (unit == UnitSystem.METRIC) listOf(3.0, 5.0, 10.0, 21.0975, 42.195) else listOf(2.0, 3.0, 5.0, 13.1094, 26.2188)).map { v ->
                    Preset(if (v > 40 || v in 26.0..27.0) "Marathon" else if (v in 13.0..14.0 || v in 21.0..22.0) "Half" else "${v.toInt()} ${unit.distanceLabel}", kotlin.math.abs(unit.toUnits(distance) - v) < 0.01) { distance = unit.toMeters(v) }
                },
            )
            GoalType.DURATION -> Picker(
                (duration / 60).roundToInt().toString(), "min", "duration",
                { duration = (duration - 300).coerceAtLeast(300.0) }, { duration = (duration + 300).coerceAtMost(12 * 3_600.0) },
                listOf(15, 20, 30, 45, 60, 90).map { m -> Preset("$m min", (duration / 60).roundToInt() == m) { duration = m * 60.0 } },
            )
            GoalType.CALORIES -> Picker(
                calories.roundToInt().toString(), "kcal", "calories",
                { calories = (calories - 50).coerceAtLeast(50.0) }, { calories = (calories + 50).coerceAtMost(5_000.0) },
                listOf(200, 300, 500, 800).map { c -> Preset("$c kcal", calories.roundToInt() == c) { calories = c.toDouble() } },
            )
        }
    }
    BigButton("SET GOAL", {
        onDone(
            when (type) {
                GoalType.OPEN -> RunGoal.Open
                GoalType.DISTANCE -> RunGoal(type, distance)
                GoalType.DURATION -> RunGoal(type, duration)
                GoalType.CALORIES -> RunGoal(type, calories)
            },
        )
    }, Modifier.padding(top = 18.dp).fillMaxWidth())
}

private class Preset(val label: String, val selected: Boolean, val pick: () -> Unit)

@Composable
private fun Picker(value: String, unit: String, description: String, onMinus: () -> Unit, onPlus: () -> Unit, presets: List<Preset>) {
    Column {
        ValueStepper(value, unit, onMinus, onPlus, description)
        Row(Modifier.padding(top = 18.dp).horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            presets.forEach { Chip(it.label, it.selected, it.pick) }
        }
    }
}

@Composable
fun LayersPicker(layers: MapLayers, onChange: (MapLayers) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        MapLook.entries.forEach { look -> ChoiceCard(look.label, layers.style == look, { onChange(layers.copy(style = look)) }, body = look.description, icon = if (look == MapLook.DARK) AppIcons.Moon else AppIcons.Sun) }
        CardGroup {
            ToggleRow("Place names", layers.labels, { onChange(layers.copy(labels = it)) }, icon = AppIcons.Map)
            RowDivider()
            ToggleRow("Paths and trails", layers.paths, { onChange(layers.copy(paths = it)) }, body = "Footways, tracks and park paths", icon = AppIcons.Road)
            RowDivider()
            ToggleRow("Hills", layers.terrain, { onChange(layers.copy(terrain = it)) }, body = "Shaded relief", icon = AppIcons.Mountain)
            RowDivider()
            ToggleRow("3D buildings", layers.buildings, { onChange(layers.copy(buildings = it)) }, icon = AppIcons.Layers)
            RowDivider()
            ToggleRow("My past routes", layers.pastRoutes, { onChange(layers.copy(pastRoutes = it)) }, body = "Everything you have saved, faintly", icon = AppIcons.RoutePin)
        }
    }
}

@Composable
fun CoachPanel(settings: CoachSettings, unit: UnitSystem, type: ActivityType, onChange: (CoachSettings) -> Unit, onSample: () -> Unit) {
    CardGroup {
        ToggleRow("Voice coach", settings.enabled, { onChange(settings.copy(enabled = it)) }, body = "Speaks over your music while you run", icon = AppIcons.Volume)
    }
    Text("How often", Modifier.padding(top = 20.dp, bottom = 10.dp), style = AppType.rowTitle)
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        CoachInterval.entries.forEach { i -> Chip(i.labelFor(unit), settings.interval == i, { onChange(settings.copy(interval = i, enabled = true)) }) }
    }
    Text("What to say", Modifier.padding(top = 20.dp, bottom = 10.dp), style = AppType.rowTitle)
    val pace = if (type == ActivityType.CYCLE) "speed" else "pace"
    CardGroup {
        ToggleRow("Distance", settings.sayDistance, { onChange(settings.copy(sayDistance = it)) }, enabled = settings.enabled)
        RowDivider()
        ToggleRow("Time", settings.sayTime, { onChange(settings.copy(sayTime = it)) }, enabled = settings.enabled)
        RowDivider()
        ToggleRow("Average $pace", settings.sayAveragePace, { onChange(settings.copy(sayAveragePace = it)) }, enabled = settings.enabled)
        if (type != ActivityType.CYCLE) {
            RowDivider()
            ToggleRow("Last ${unit.spokenSingular}'s pace", settings.saySplitPace, { onChange(settings.copy(saySplitPace = it)) }, enabled = settings.enabled)
        }
        RowDivider()
        ToggleRow("Heart rate", settings.sayHeartRate, { onChange(settings.copy(sayHeartRate = it)) }, body = "When a sensor is connected", enabled = settings.enabled)
        RowDivider()
        ToggleRow("Calories", settings.sayCalories, { onChange(settings.copy(sayCalories = it)) }, enabled = settings.enabled)
        RowDivider()
        ToggleRow("Start, pause, goal and GPS messages", settings.sayEvents, { onChange(settings.copy(sayEvents = it)) }, enabled = settings.enabled)
    }
    Text("Speed", Modifier.padding(top = 20.dp, bottom = 10.dp), style = AppType.rowTitle)
    Segmented(listOf(0.85f, 1.0f, 1.2f), settings.speechRate, { onChange(settings.copy(speechRate = it)) }, { if (it < 1f) "Slow" else if (it > 1f) "Fast" else "Normal" })
    GreyButton("HEAR AN EXAMPLE", onSample, Modifier.padding(top = 18.dp).fillMaxWidth(), icon = AppIcons.Speech, enabled = settings.enabled)
}

class MusicActions(
    val onPrevious: () -> Unit = {},
    val onPlayPause: () -> Unit = {},
    val onNext: () -> Unit = {},
    val onOpen: (MusicApp) -> Unit = {},
    val onAllowTitles: () -> Unit = {},
)

@Composable
fun MusicPanel(music: MusicState, actions: MusicActions) {
    val now = music.playing
    Row(Modifier.fillMaxWidth().card().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(58.dp).clip(Shape.Small).background(Palette.CardRaised), contentAlignment = Alignment.Center) {
            if (now?.art != null) Image(now.art, null, Modifier.size(58.dp), contentScale = ContentScale.Crop) else Icon(AppIcons.Music, null, Modifier.size(26.dp), tint = Palette.Lime)
        }
        Column(Modifier.weight(1f).padding(start = 14.dp)) {
            Text(now?.title ?: if (music.isAudioActive) "Music is playing" else "Nothing is playing", style = AppType.rowTitle, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(now?.let { listOf(it.artist, it.app).filter(String::isNotBlank).joinToString(" · ") } ?: "Press play to continue your last player", style = AppType.rowBody, color = Palette.TextSecondary, maxLines = 2, overflow = TextOverflow.Ellipsis)
        }
    }
    val playing = now?.isPlaying ?: music.isAudioActive
    Row(Modifier.fillMaxWidth().padding(vertical = 18.dp), horizontalArrangement = Arrangement.SpaceEvenly, verticalAlignment = Alignment.CenterVertically) {
        CircleButton(AppIcons.Previous, "Previous track", actions.onPrevious, size = 54.dp)
        CircleButton(if (playing) AppIcons.Pause else AppIcons.Play, if (playing) "Pause music" else "Play music", actions.onPlayPause, size = 72.dp, color = Palette.Lime, border = Palette.Lime, tint = Palette.OnLime, iconSize = 28.dp)
        CircleButton(AppIcons.Next, "Next track", actions.onNext, size = 54.dp)
    }
    if (!music.canSeeTitle) {
        Column(Modifier.fillMaxWidth().card().clickable(role = Role.Button, onClick = actions.onAllowTitles).padding(14.dp)) {
            Note(AppIcons.Info, "The buttons already work. To show song titles and covers here, allow notification access for IMRAN RUNNER. It is used only to read the current song.")
            Text("OPEN NOTIFICATION ACCESS", Modifier.padding(start = 28.dp, top = 10.dp), style = AppType.caps.copy(fontSize = 13.sp), color = Palette.Lime)
        }
    }
    if (music.apps.isNotEmpty()) {
        Text("Open a player", Modifier.padding(top = 20.dp, bottom = 10.dp), style = AppType.rowTitle)
        CardGroup {
            music.apps.forEachIndexed { i, app ->
                if (i > 0) RowDivider()
                Row(Modifier.fillMaxWidth().clickable(role = Role.Button) { actions.onOpen(app) }.heightIn(min = 56.dp).padding(horizontal = 14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(34.dp), contentAlignment = Alignment.Center) {
                        if (app.icon != null) Image(app.icon, null, Modifier.size(32.dp)) else Icon(AppIcons.Headphones, null, Modifier.size(24.dp))
                    }
                    Text(app.name, Modifier.weight(1f).padding(start = 14.dp), style = AppType.rowTitle)
                    Icon(AppIcons.Open, null, Modifier.size(18.dp), tint = Palette.TextSecondary)
                }
            }
        }
    }
}
