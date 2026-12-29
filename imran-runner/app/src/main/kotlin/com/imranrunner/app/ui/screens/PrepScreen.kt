package com.imranrunner.app.ui.screens

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.GpsProblem
import com.imranrunner.app.model.GpsStatus
import com.imranrunner.app.model.MapLayers
import com.imranrunner.app.model.MusicState
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.BarIcon
import com.imranrunner.app.ui.components.ChoiceCard
import com.imranrunner.app.ui.components.CircleButton
import com.imranrunner.app.ui.components.ConfirmDialog
import com.imranrunner.app.ui.components.MapRuler
import com.imranrunner.app.ui.components.SignalBars
import com.imranrunner.app.ui.components.StartCircle
import com.imranrunner.app.ui.components.TitleBar
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.components.color
import com.imranrunner.app.ui.components.icon
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.SignalQuality
import com.imranrunner.core.voice.CoachSettings
import kotlin.math.roundToInt

data class PrepState(
    val type: ActivityType = ActivityType.RUN,
    val goal: RunGoal = RunGoal.Open,
    val unit: UnitSystem = UnitSystem.METRIC,
    val gps: GpsStatus = GpsStatus(),
    val coach: CoachSettings = CoachSettings(),
    val music: MusicState = MusicState(),
    val layers: MapLayers = MapLayers(),
    /** Null until the map has been laid out. */
    val metersPerDp: Double? = null,
    val following: Boolean = true,
)

class PrepActions(
    val onBack: () -> Unit = {},
    val onSettings: () -> Unit = {},
    val onStart: () -> Unit = {},
    val onType: (ActivityType) -> Unit = {},
    val onGoal: (RunGoal) -> Unit = {},
    val onCoach: (CoachSettings) -> Unit = {},
    val onCoachSample: () -> Unit = {},
    val onLayers: (MapLayers) -> Unit = {},
    val onRecenter: () -> Unit = {},
    val onGps: () -> Unit = {},
    val music: MusicActions = MusicActions(),
)

private enum class PrepSheet { TYPE, GOAL, LAYERS, MUSIC, COACH }

@Composable
fun PrepScreen(state: PrepState, actions: PrepActions, map: @Composable (Modifier) -> Unit) {
    var sheet by remember { mutableStateOf<PrepSheet?>(null) }
    var askWeak by remember { mutableStateOf(false) }
    fun start() {
        when {
            state.gps.problem != null -> actions.onGps()
            !state.gps.isReady -> askWeak = true
            else -> actions.onStart()
        }
    }
    BoxWithConstraints(Modifier.fillMaxSize().background(Palette.Background)) {
        val roomy = maxHeight > 700.dp
        Column(Modifier.fillMaxSize().topInset(), horizontalAlignment = Alignment.CenterHorizontally) {
            TitleBar(state.type.screenTitle, actions.onBack) { BarIcon(AppIcons.Settings, "Recording settings", actions.onSettings, size = 26.dp) }
            Box(Modifier.fillMaxWidth().weight(1f)) {
                map(Modifier.fillMaxSize())
                if (state.metersPerDp != null) {
                    MapRuler(state.metersPerDp, state.unit == UnitSystem.METRIC, Modifier.align(Alignment.BottomStart).padding(start = 4.dp, bottom = 22.dp))
                }
                Column(Modifier.align(Alignment.BottomEnd).padding(end = 14.dp, bottom = 16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    CircleButton(AppIcons.Recenter, "Centre on my position", actions.onRecenter, size = 48.dp, iconSize = 24.dp, color = Color(0xF20A0A0A), border = Color(0xFF333333), tint = if (state.following) Palette.Text else Palette.Lime)
                    CircleButton(AppIcons.Layers, "Map layers", { sheet = PrepSheet.LAYERS }, size = 48.dp, iconSize = 24.dp, color = Color(0xF20A0A0A), border = Color(0xFF333333))
                }
            }
            Column(
                Modifier.widthIn(max = 560.dp).fillMaxWidth().padding(horizontal = 18.dp).padding(top = if (roomy) 14.dp else 9.dp),
                verticalArrangement = Arrangement.spacedBy(if (roomy) 11.dp else 7.dp),
            ) {
                GpsCard(state.gps, actions.onGps)
                PickerPill(state.type.icon, state.type.label) { sheet = PrepSheet.TYPE }
                PickerPill(AppIcons.Target, goalLabel(state.goal, state.unit)) { sheet = PrepSheet.GOAL }
            }
            Row(
                Modifier.widthIn(max = 480.dp).fillMaxWidth().bottomInset().padding(vertical = if (roomy) 18.dp else 9.dp, horizontal = 20.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                CircleButton(AppIcons.Music, "Music", { sheet = PrepSheet.MUSIC }, size = if (roomy) 54.dp else 46.dp, tint = if (state.music.isAudioActive) Palette.Lime else Palette.Text)
                StartCircle("START", { start() }, diameter = if (roomy) 114.dp else 88.dp)
                CircleButton(if (state.coach.enabled) AppIcons.Volume else AppIcons.VolumeOff, "Voice coach", { sheet = PrepSheet.COACH }, size = if (roomy) 54.dp else 46.dp)
            }
        }
    }

    AppSheet(sheet == PrepSheet.TYPE, { sheet = null }, "Activity") {
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            ActivityType.entries.forEach { t ->
                ChoiceCard(t.label, t == state.type, { actions.onType(t); sheet = null }, icon = t.icon, body = when (t) {
                    ActivityType.RUN -> "Pace, splits and running records"
                    ActivityType.WALK -> "Tuned for lower speeds and shorter steps"
                    ActivityType.CYCLE -> "Speed instead of pace, no step count"
                })
            }
        }
    }
    AppSheet(sheet == PrepSheet.GOAL, { sheet = null }, "Goal") { GoalPicker(state.goal, state.unit) { actions.onGoal(it); sheet = null } }
    AppSheet(sheet == PrepSheet.LAYERS, { sheet = null }, "Map layers") { LayersPicker(state.layers, actions.onLayers) }
    AppSheet(sheet == PrepSheet.MUSIC, { sheet = null }, "Music") { MusicPanel(state.music, actions.music) }
    AppSheet(sheet == PrepSheet.COACH, { sheet = null }, "Voice coach") { CoachPanel(state.coach, state.unit, state.type, actions.onCoach, actions.onCoachSample) }
    ConfirmDialog(
        askWeak,
        "GPS is not ready yet",
        "You can start now. Time counts at once, and distance counts as soon as the phone has a good position. For an exact first kilometre, wait for the lime bars.",
        "START ANYWAY",
        { askWeak = false; actions.onStart() },
        { askWeak = false },
        dismiss = "WAIT",
        icon = AppIcons.Satellite,
    )
}

@Composable
fun GpsCard(gps: GpsStatus, onClick: () -> Unit, modifier: Modifier = Modifier) {
    val accuracy = gps.accuracyM?.roundToInt()
    val (title, body) = when {
        gps.problem == GpsProblem.PERMISSION -> "LOCATION NEEDED" to "Allow location to record your route"
        gps.problem == GpsProblem.APPROXIMATE_ONLY -> "PRECISE LOCATION NEEDED" to "Only your rough area is shared now"
        gps.problem == GpsProblem.LOCATION_OFF -> "LOCATION IS OFF" to "Turn it on to record your route"
        gps.problem == GpsProblem.NO_RECEIVER -> "NO GPS IN THIS DEVICE" to "Routes cannot be recorded here"
        gps.signal >= SignalQuality.GOOD -> "GPS READY" to "Location accurate (±$accuracy m)"
        gps.signal == SignalQuality.FAIR -> "GPS READY" to "Accuracy ±$accuracy m, still improving"
        gps.signal == SignalQuality.POOR -> "WEAK GPS" to "±$accuracy m. Move away from tall buildings"
        else -> "FINDING GPS" to when {
            gps.searchingMs > 40_000 -> "This takes long. Tap for help"
            (gps.satellitesInView ?: 0) > 0 -> "${gps.satellitesInView} satellites in view"
            else -> "Keep a clear view of the sky"
        }
    }
    Row(
        modifier.fillMaxWidth().heightIn(min = 58.dp).card(RoundedCornerShape(16.dp)).clickable(role = Role.Button, onClickLabel = "GPS details", onClick = onClick)
            .semantics { liveRegion = LiveRegionMode.Polite }.padding(start = 14.dp, end = 16.dp, top = 8.dp, bottom = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        when {
            gps.problem != null -> Icon(AppIcons.Warning, null, Modifier.size(24.dp), tint = Palette.Warning)
            gps.signal.isReady -> Box(Modifier.size(24.dp).clip(CircleShape).background(Palette.Lime), contentAlignment = Alignment.Center) { Icon(AppIcons.Check, null, Modifier.size(16.dp), tint = Palette.OnLime) }
            else -> Searching()
        }
        Column(Modifier.weight(1f).padding(start = 16.dp, end = 8.dp)) {
            Text(title, style = AppType.caps.copy(letterSpacing = 0.sp, fontSize = 14.sp), maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(body, Modifier.padding(top = 1.dp), style = AppType.small.copy(fontSize = 12.5.sp), color = Palette.TextSecondary, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
        if (gps.problem == null) SignalBars(gps.signal) else Icon(AppIcons.ChevronRight, null, Modifier.size(22.dp))
    }
}

@Composable
private fun Searching() {
    val pulse by rememberInfiniteTransition().animateFloat(1f, 0.35f, infiniteRepeatable(tween(850, easing = LinearEasing), RepeatMode.Reverse))
    Icon(AppIcons.Satellite, "Searching", Modifier.size(24.dp).alpha(pulse), tint = SignalQuality.FAIR.color)
}

@Composable
private fun PickerPill(icon: ImageVector, text: String, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().height(50.dp).clip(Shape.Pill).background(Palette.Card).border(1.dp, Color(0xFF6A6A6A), Shape.Pill).clickable(role = Role.DropdownList, onClick = onClick).padding(start = 18.dp, end = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icon, null, Modifier.size(23.dp))
        Text(text, Modifier.weight(1f).padding(start = 16.dp), style = AppType.bodyStrong.copy(fontWeight = FontWeight.Medium), maxLines = 1, overflow = TextOverflow.Ellipsis)
        Icon(AppIcons.ChevronDown, null, Modifier.size(22.dp))
    }
}
