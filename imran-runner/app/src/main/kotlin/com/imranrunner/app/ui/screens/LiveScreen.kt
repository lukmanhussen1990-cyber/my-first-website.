package com.imranrunner.app.ui.screens

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.waitForUpOrCancellation
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.onClick
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.GpsStatus
import com.imranrunner.app.model.MusicState
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.CircleButton
import com.imranrunner.app.ui.components.GoalBar
import com.imranrunner.app.ui.components.Measurement
import com.imranrunner.app.ui.components.Metric
import com.imranrunner.app.ui.components.SignalBars
import com.imranrunner.app.ui.components.TextAction
import com.imranrunner.app.ui.components.VerticalRule
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.components.color
import com.imranrunner.app.ui.components.icon
import com.imranrunner.app.ui.components.shrinkToFit
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.PlatformBackHandler
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.reducedMotion
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.GoalType
import com.imranrunner.core.model.Lap
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.LiveStats
import com.imranrunner.core.tracking.Phase
import com.imranrunner.core.tracking.SignalQuality
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.util.Locale

@Immutable
data class LiveState(
    val stats: LiveStats = LiveStats(),
    val unit: UnitSystem = UnitSystem.METRIC,
    val gps: GpsStatus = GpsStatus(),
    val following: Boolean = true,
    val music: MusicState = MusicState(),
    /** Shown for a few seconds after the flag was pressed. */
    val freshLap: Lap? = null,
    val locked: Boolean = false,
)

class LiveActions(
    val onPause: () -> Unit = {},
    val onLap: () -> Unit = {},
    val onLock: (Boolean) -> Unit = {},
    val onRecenter: () -> Unit = {},
    val onGps: () -> Unit = {},
    val music: MusicActions = MusicActions(),
)

/** One reading, ready to print. */
@Immutable
class Reading(val icon: ImageVector, val value: String, val unit: String?, val label: String)

private fun UnitSystem.cap(text: String) = text.uppercase(Locale.ENGLISH)

/** Everything measured while moving, most useful first. A dash means the sensor has not reported. */
fun readings(s: LiveStats, unit: UnitSystem): List<Reading> {
    val onFoot = s.activity.isOnFoot
    return listOf(
        Reading(AppIcons.Stopwatch, Formats.duration(s.movingMs), null, "TIME"),
        if (onFoot) Reading(AppIcons.Gauge, Formats.pace(s.currentPaceSecPerKm, unit), unit.cap(unit.paceLabel), "PACE") else Reading(AppIcons.Gauge, Formats.speed(s.currentSpeedMps, unit), unit.cap(unit.speedLabel), "SPEED"),
        Reading(AppIcons.Heart, s.heartRate?.toString() ?: "--", "BPM", "HEART RATE"),
        if (onFoot) Reading(AppIcons.TrendingUp, Formats.pace(s.averagePaceSecPerKm, unit), unit.cap(unit.paceLabel), "AVG PACE") else Reading(AppIcons.TrendingUp, Formats.speed(s.averageSpeedMps, unit), unit.cap(unit.speedLabel), "AVG SPEED"),
        if (onFoot) Reading(AppIcons.Bolt, Formats.speed(s.currentSpeedMps, unit), unit.cap(unit.speedLabel), "SPEED") else Reading(AppIcons.Bolt, Formats.speed(s.maxSpeedMps, unit), unit.cap(unit.speedLabel), "MAX SPEED"),
        Reading(AppIcons.Flame, Formats.calories(s.calories), "KCAL", "CALORIES"),
        Reading(AppIcons.Clock, Formats.duration(s.elapsedMs), null, "ELAPSED"),
        Reading(AppIcons.Mountain, Formats.elevation(s.elevationGainM, unit), unit.cap(unit.elevationLabel), "CLIMB"),
        if (onFoot) Reading(AppIcons.Steps, s.steps?.let { Formats.grouped(it.toLong()) } ?: "--", null, "STEPS") else Reading(AppIcons.Stopwatch, Formats.duration(s.pausedMs), null, "STOPPED"),
    )
}

@Composable
fun LiveScreen(state: LiveState, actions: LiveActions, map: @Composable (Modifier) -> Unit) {
    var musicOpen by remember { mutableStateOf(false) }
    val s = state.stats
    val unit = state.unit
    // Leaving by accident with a sweaty thumb would hide the run; going back does nothing while locked.
    PlatformBackHandler(state.locked) {}
    BoxWithConstraints(Modifier.fillMaxSize().background(Palette.Background).topInset().bottomInset(), contentAlignment = Alignment.TopCenter) {
        val roomy = maxHeight >= 690.dp
        val wide = maxWidth > 600.dp
        Column(Modifier.widthIn(max = 720.dp).fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally) {
            LiveHeader(state, actions.onGps)
            Measurement(
                Formats.distance(s.distanceM, unit), unit.cap(unit.distanceLabel),
                if (roomy) (if (wide) 150.sp else 120.sp) else 100.sp,
                Modifier.padding(top = if (roomy) 8.dp else 0.dp, start = 14.dp, end = 14.dp),
                unitSize = if (roomy) 38.sp else 32.sp, gap = 5.dp, ticking = true,
            )
            GoalLine(s, unit, Modifier.padding(horizontal = 26.dp).padding(top = if (roomy) 12.dp else 6.dp))
            val all = readings(s, unit)
            if (roomy) {
                ReadingRow(all.subList(0, 3), Modifier.padding(horizontal = 12.dp, vertical = 14.dp), 31.sp)
                Column(Modifier.padding(horizontal = 14.dp).fillMaxWidth().card().padding(vertical = 10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SmallRow(all.subList(3, 6))
                    SmallRow(all.subList(6, 9))
                }
            } else {
                ReadingPager(all)
            }
            MapCard(state, actions, { musicOpen = true }, map, Modifier.weight(1f).padding(horizontal = 9.dp).padding(top = if (roomy) 12.dp else 6.dp))
            Row(
                Modifier.widthIn(max = 460.dp).fillMaxWidth().padding(horizontal = 20.dp, vertical = if (roomy) 18.dp else 12.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                val side = if (roomy) 56.dp else 48.dp
                CircleButton(AppIcons.Lock, "Lock the screen", { actions.onLock(true) }, size = side)
                BigButton("PAUSE", actions.onPause, Modifier.width(if (roomy) 176.dp else 154.dp), icon = AppIcons.Pause, iconSize = 22.dp, shape = Shape.Pill, minHeight = if (roomy) 62.dp else 54.dp)
                CircleButton(AppIcons.Flag, "Mark a lap", actions.onLap, size = side)
            }
        }
    }
    LockOverlay(state.locked, { actions.onLock(false) })
    AppSheet(musicOpen, { musicOpen = false }, "Music") { MusicPanel(state.music, actions.music) }
}

@Composable
private fun LiveHeader(state: LiveState, onGps: () -> Unit) {
    val s = state.stats
    val stopped = s.phase == Phase.AUTO_PAUSED
    Box(Modifier.fillMaxWidth().height(48.dp)) {
        Row(Modifier.align(Alignment.Center).semantics(mergeDescendants = true) { liveRegion = LiveRegionMode.Polite }, verticalAlignment = Alignment.CenterVertically) {
            Icon(if (stopped) AppIcons.Pause else s.activity.icon, null, Modifier.size(if (stopped) 17.dp else 23.dp), tint = Palette.Lime)
            Text(if (stopped) "AUTO-PAUSED" else s.activity.inProgressLabel, Modifier.padding(start = 9.dp), style = AppType.appBar.copy(fontSize = 14.sp, letterSpacing = 0.6.sp))
        }
        Row(
            Modifier.align(Alignment.CenterEnd).clip(Shape.Small).clickable(role = Role.Button, onClickLabel = "GPS details", onClick = onGps).height(44.dp).padding(horizontal = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("GPS", Modifier.padding(end = 6.dp), style = AppType.tiny.copy(fontSize = 12.sp))
            SignalBars(state.gps.signal, width = 15.dp, height = 13.dp, count = 4)
        }
    }
}

@Composable
private fun GoalLine(s: LiveStats, unit: UnitSystem, modifier: Modifier) {
    if (s.goal.isOpen) return
    val left = when (s.goal.type) {
        GoalType.DISTANCE -> "${Formats.distance((s.goal.value - s.distanceM).coerceAtLeast(0.0), unit)} ${unit.distanceLabel} to go"
        GoalType.DURATION -> "${Formats.duration((s.goal.value * 1_000).toLong() - s.movingMs)} to go"
        else -> "${Formats.calories((s.goal.value - s.calories).coerceAtLeast(0.0))} kcal to go"
    }
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Icon(AppIcons.TargetArrow, null, Modifier.size(17.dp), tint = Palette.Lime)
        GoalBar(s.goalProgress, Modifier.padding(horizontal = 10.dp).weight(1f), height = 7.dp)
        Text(if (s.goalProgress >= 1) "GOAL REACHED" else left, style = AppType.rowBody.copy(fontSize = 14.sp), color = if (s.goalProgress >= 1) Palette.Lime else Palette.TextSecondary, maxLines = 1)
    }
}

@Composable
private fun ReadingRow(items: List<Reading>, modifier: Modifier = Modifier, size: TextUnit = 30.sp) {
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        items.forEachIndexed { i, r ->
            if (i > 0) VerticalRule(42.dp)
            Metric(r.icon, r.value, r.unit, r.label, Modifier.weight(1f), valueSize = size, iconSize = 22.dp, ticking = true)
        }
    }
}

@Composable
private fun SmallRow(items: List<Reading>) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        items.forEachIndexed { i, r ->
            if (i > 0) VerticalRule(28.dp)
            Metric(null, r.value, r.unit, r.label, Modifier.weight(1f), valueSize = 22.sp, ticking = true, spacing = 2.dp)
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun ReadingPager(all: List<Reading>) {
    val pages = all.chunked(3)
    val pager = rememberPagerState(pageCount = { pages.size })
    HorizontalPager(pager, Modifier.fillMaxWidth().padding(top = 8.dp)) { page -> ReadingRow(pages[page], Modifier.padding(horizontal = 10.dp)) }
    Row(Modifier.padding(top = 5.dp).semantics { contentDescription = "Readings, page ${pager.currentPage + 1} of ${pages.size}. Swipe for more." }, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        repeat(pages.size) { i -> Box(Modifier.size(width = if (i == pager.currentPage) 14.dp else 5.dp, height = 5.dp).clip(Shape.Pill).background(if (i == pager.currentPage) Palette.Lime else Color(0xFF4A4A4A))) }
    }
}

@Composable
private fun MapCard(state: LiveState, actions: LiveActions, onMusic: () -> Unit, map: @Composable (Modifier) -> Unit, modifier: Modifier) {
    Box(modifier.fillMaxWidth().card(color = Palette.MapLand)) {
        map(Modifier.fillMaxSize())
        Column(Modifier.align(Alignment.TopCenter).padding(10.dp), verticalArrangement = Arrangement.spacedBy(8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            val problem = state.gps.problem != null || state.gps.signal == SignalQuality.NONE
            AnimatedVisibility(problem, enter = fadeIn() + expandVertically(), exit = fadeOut() + shrinkVertically()) {
                MapNotice(AppIcons.Satellite, if (state.gps.problem != null) "Location is not available" else "No GPS signal. Time keeps counting", SignalQuality.POOR.color, actions.onGps)
            }
            AnimatedVisibility(state.freshLap != null, enter = fadeIn() + expandVertically(), exit = fadeOut() + shrinkVertically()) {
                var shown by remember { mutableStateOf(state.freshLap) }
                if (state.freshLap != null) shown = state.freshLap
                shown?.let { lap ->
                    val pace = if (state.stats.activity.isOnFoot) "${Formats.pace(lap.paceSecPerKm, state.unit)} ${state.unit.paceLabel}" else "${Formats.speed(lap.distanceM / (lap.movingMs / 1_000.0), state.unit)} ${state.unit.speedLabel}"
                    MapNotice(AppIcons.Flag, "Lap ${lap.index}   ${Formats.distance(lap.distanceM, state.unit)} ${state.unit.distanceLabel}   ${Formats.duration(lap.movingMs)}   $pace", Palette.Lime, null)
                }
            }
        }
        CircleButton(AppIcons.Music, "Music", onMusic, Modifier.align(Alignment.BottomStart).padding(9.dp), size = 42.dp, iconSize = 19.dp, color = Color(0xF20A0A0A), tint = if (state.music.isAudioActive) Palette.Lime else Palette.Text)
        CircleButton(AppIcons.Navigation, "Follow my position", actions.onRecenter, Modifier.align(Alignment.BottomEnd).padding(9.dp), size = 42.dp, iconSize = 19.dp, color = Color(0xF20A0A0A), tint = if (state.following) Palette.Text else Palette.Lime)
    }
}

@Composable
private fun MapNotice(icon: ImageVector, text: String, tint: Color, onClick: (() -> Unit)?) {
    Row(
        Modifier.clip(Shape.Pill).background(Color(0xF0101010)).border(1.dp, Color(0xFF3A3A3A), Shape.Pill).then(if (onClick != null) Modifier.clickable(role = Role.Button, onClick = onClick) else Modifier)
            .semantics { liveRegion = LiveRegionMode.Polite }.padding(horizontal = 14.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icon, null, Modifier.size(17.dp), tint = tint)
        Text(text, Modifier.padding(start = 9.dp).shrinkToFit(), style = AppType.rowTitle.copy(fontSize = 15.sp), maxLines = 1, softWrap = false)
    }
}

/** Swallows every touch, so rain and pockets cannot pause a run. Holding the lock for a second opens it. */
@Composable
fun LockOverlay(locked: Boolean, onUnlock: () -> Unit) {
    AnimatedVisibility(locked, enter = fadeIn(tween(160)), exit = fadeOut(tween(200))) {
        val hold = remember { Animatable(0f) }
        val scope = rememberCoroutineScope()
        Box(
            Modifier.fillMaxSize().background(Color(0x99000000)).pointerInput(Unit) { awaitEachGesture { do { val e = awaitPointerEvent(); e.changes.forEach { it.consume() } } while (e.changes.any { it.pressed }) } }.bottomInset(),
            contentAlignment = Alignment.BottomCenter,
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text("SCREEN LOCKED", style = AppType.caps)
                Text("Hold to unlock", Modifier.padding(top = 3.dp, bottom = 14.dp), style = AppType.small, color = Palette.TextSecondary)
                Box(
                    Modifier
                        .padding(bottom = 14.dp)
                        .size(92.dp)
                        .semantics {
                            contentDescription = "Unlock the screen"
                            // Holding is only there against accidents; TalkBack users act on purpose already.
                            onClick { onUnlock(); true }
                        }
                        .pointerInput(Unit) {
                            awaitEachGesture {
                                awaitFirstDown().consume()
                                val filling = scope.launch {
                                    hold.animateTo(1f, tween(900, easing = LinearEasing))
                                    onUnlock()
                                }
                                waitForUpOrCancellation()
                                filling.cancel()
                                scope.launch { hold.animateTo(0f, tween(180)) }
                            }
                        },
                    contentAlignment = Alignment.Center,
                ) {
                    Canvas(Modifier.fillMaxSize().padding(4.dp)) {
                        drawCircle(Color(0xFF3C3C3C), style = Stroke(5.dp.toPx()))
                        drawArc(Palette.Lime, -90f, 360f * hold.value, false, style = Stroke(5.dp.toPx(), cap = StrokeCap.Round))
                    }
                    Box(Modifier.size(68.dp).clip(CircleShape).background(Palette.Lime), contentAlignment = Alignment.Center) {
                        Icon(if (hold.value > 0.6f) AppIcons.Unlock else AppIcons.Lock, null, Modifier.size(27.dp), tint = Palette.OnLime)
                    }
                }
            }
        }
    }
}

/** 3, 2, 1. The engine starts on zero, not before. */
@Composable
fun CountdownScreen(seconds: Int, type: ActivityType, onSkip: () -> Unit, onCancel: () -> Unit) {
    PlatformBackHandler(true, onCancel)
    val still = reducedMotion()
    Box(
        Modifier.fillMaxSize().background(Palette.Lime).clickable(remember { MutableInteractionSource() }, null, onClickLabel = "Start now", onClick = onSkip).topInset().bottomInset(),
        contentAlignment = Alignment.Center,
    ) {
        Row(Modifier.align(Alignment.TopCenter).padding(top = 28.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(type.icon, null, Modifier.size(28.dp), tint = Palette.OnLime)
            Text("GET READY", Modifier.padding(start = 10.dp), style = AppType.appBar.copy(fontSize = 17.sp), color = Palette.OnLime)
        }
        AnimatedContent(
            seconds,
            transitionSpec = { (if (still) fadeIn(tween(1)) else scaleIn(tween(240), 1.6f) + fadeIn(tween(140))) togetherWith fadeOut(tween(120)) },
        ) { n ->
            Text(
                if (n > 0) n.toString() else "GO",
                Modifier.semantics { liveRegion = LiveRegionMode.Assertive },
                style = AppType.poster(if (n > 0) 300.sp else 210.sp),
                color = Palette.OnLime,
                maxLines = 1,
                softWrap = false,
            )
        }
        Column(Modifier.align(Alignment.BottomCenter).padding(bottom = 22.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text("Tap anywhere to start now", style = AppType.bodyStrong, color = Palette.OnLime)
            TextAction("CANCEL", onCancel, Modifier.padding(top = 4.dp), color = Palette.OnLime)
        }
    }
}
