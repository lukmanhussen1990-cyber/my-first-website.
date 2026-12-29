package com.imranrunner.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.coerceAtMost
import androidx.compose.ui.unit.coerceIn
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.Activity
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.ButtonLook
import com.imranrunner.app.ui.components.EmptyState
import com.imranrunner.app.ui.components.GoalBar
import com.imranrunner.app.ui.components.HorizontalRule
import com.imranrunner.app.ui.components.Measurement
import com.imranrunner.app.ui.components.RouteThumbnail
import com.imranrunner.app.ui.components.ScreenPadding
import com.imranrunner.app.ui.components.TextAction
import com.imranrunner.app.ui.components.VerticalRule
import com.imranrunner.app.ui.components.WeekBars
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.components.icon
import com.imranrunner.app.ui.components.shrinkToFit
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.analysis.PeriodStats
import com.imranrunner.core.analysis.PeriodSummary
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.UnitSystem
import java.time.LocalDate
import java.util.Locale

@Immutable
data class HomeState(
    val name: String,
    val unit: UnitSystem = UnitSystem.METRIC,
    val week: PeriodStats = PeriodStats(PeriodSummary(), List(7) { 0.0 }),
    val weeklyGoalM: Double = 0.0,
    val latest: Activity? = null,
    val latestMap: ImageBitmap? = null,
    /** Set while an activity is being recorded or is paused. */
    val inProgress: InProgress? = null,
    val today: LocalDate = LocalDate.now(),
    val loading: Boolean = false,
)

@Immutable
data class InProgress(val type: ActivityType, val distanceM: Double, val movingMs: Long, val paused: Boolean)

@Composable
fun HomeScreen(
    state: HomeState,
    onStart: () -> Unit,
    onReturnToRun: () -> Unit,
    onSeeAll: () -> Unit,
    onOpen: (Activity) -> Unit,
    onGoal: () -> Unit,
    onPremium: () -> Unit,
) {
    BoxWithConstraints(Modifier.fillMaxSize().background(Palette.Background).topInset(), contentAlignment = Alignment.TopCenter) {
        // The design is drawn for short phones. Taller ones give the space to the chart and the map instead of leaving a hole.
        val short = maxHeight < 580.dp
        val spare = (maxHeight - 628.dp).coerceIn(0.dp, 220.dp)
        Column(Modifier.fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally) {
            Column(Modifier.widthIn(max = 600.dp).fillMaxWidth().weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = ScreenPadding)) {
                Greeting(state.name, onPremium, Modifier.padding(top = 12.dp + spare * 0.07f))
                WeekCard(state, onGoal, short, spare * 0.32f, (this@BoxWithConstraints.maxWidth.coerceAtMost(600.dp) - 32.dp) * 0.515f, Modifier.padding(top = 14.dp + spare * 0.05f))
                Row(Modifier.fillMaxWidth().padding(top = if (short) 4.dp else 10.dp + spare * 0.04f, start = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(if (state.latest == null || state.latest.type == ActivityType.RUN) "LATEST RUN" else "LATEST ACTIVITY", Modifier.weight(1f).semantics { heading() }, style = AppType.caps.copy(fontSize = 15.sp, letterSpacing = 0.sp))
                    TextAction("SEE ALL", onSeeAll, style = AppType.caps.copy(fontWeight = FontWeight.Medium, fontSize = 13.sp), trailing = AppIcons.ChevronRight)
                }
                if (state.latest != null) {
                    LatestCard(state.latest, state, spare * 0.34f) { onOpen(state.latest) }
                } else if (!state.loading) {
                    EmptyState(AppIcons.Runner, "Your first run goes here", "Press START RUN when you are outside. Your route, time and pace appear here as soon as you save it.", Modifier.card())
                }
                Spacer(Modifier.height(12.dp))
            }
            Box(Modifier.widthIn(max = 600.dp).fillMaxWidth().padding(horizontal = ScreenPadding).padding(top = 4.dp, bottom = if (short) 12.dp else 16.dp)) {
                if (state.inProgress == null) {
                    BigButton("START RUN", onStart, Modifier.fillMaxWidth(), icon = AppIcons.Play, iconSize = 22.dp, look = ButtonLook.SANS, shape = Shape.Pill)
                } else {
                    ReturnBar(state.inProgress, state.unit, onReturnToRun)
                }
            }
        }
    }
}

@Composable
private fun Greeting(name: String, onPremium: () -> Unit, modifier: Modifier) {
    Row(modifier.fillMaxWidth().padding(start = 4.dp), verticalAlignment = Alignment.Top) {
        Column(Modifier.weight(1f)) {
            Text(if (name.isBlank()) "Hi, runner" else "Hi, $name", Modifier.semantics { heading() }, style = AppType.greeting, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text("READY FOR A RUN?", Modifier.padding(top = 5.dp), style = AppType.spaced, color = Palette.TextSecondary)
        }
        Row(
            Modifier.clip(Shape.Small).clickable(role = Role.Button, onClickLabel = "See what is included", onClick = onPremium).heightIn(min = 44.dp).padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(AppIcons.Crown, null, Modifier.size(21.dp), tint = Palette.Lime)
            Text("PREMIUM", Modifier.padding(start = 7.dp), style = AppType.caps.copy(fontSize = 12.5.sp, letterSpacing = 0.5.sp), color = Palette.Lime)
        }
    }
}

@Composable
private fun WeekCard(state: HomeState, onGoal: () -> Unit, short: Boolean, extra: Dp, chartWidth: Dp, modifier: Modifier) {
    val unit = state.unit
    val summary = state.week.summary
    Column(modifier.fillMaxWidth().card()) {
        Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 12.dp, top = 13.dp).height(IntrinsicSize.Min)) {
            Column(Modifier.weight(1f).semantics(mergeDescendants = true) {}) {
                Text("THIS WEEK", style = AppType.caps.copy(fontWeight = FontWeight.Medium, fontSize = 13.sp), color = Palette.TextSecondary)
                Text("DISTANCE", Modifier.padding(top = 3.dp), style = AppType.caps.copy(fontWeight = FontWeight.Medium, fontSize = 12.5.sp))
                Spacer(Modifier.weight(1f))
                Measurement(Formats.distance(summary.distanceM, unit, 1), unit.distanceLabel.uppercase(Locale.ENGLISH), 66.sp * (1 + extra.value / 420), Modifier.padding(top = 8.dp, bottom = 12.dp), unitSize = 23.sp, gap = 5.dp)
            }
            WeekBars(state.week.barsM, unit, Modifier.padding(start = 6.dp, bottom = 13.dp).width(chartWidth).align(Alignment.Bottom), tallest = 62.dp + extra)
        }
        if (!short) {
            HorizontalRule(Modifier.padding(horizontal = 14.dp))
            Row(Modifier.fillMaxWidth().padding(vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
                SmallStat(AppIcons.Stopwatch, Formats.duration(summary.movingMs), "Time", Modifier.weight(1f))
                VerticalRule(28.dp)
                SmallStat(AppIcons.Gauge, "${Formats.pace(summary.paceSecPerKm, unit)} ${unit.paceLabel}", "Avg pace", Modifier.weight(1f))
                VerticalRule(28.dp)
                SmallStat(AppIcons.Flame, "${Formats.calories(summary.calories)} kcal", "Calories", Modifier.weight(1f))
            }
        }
        HorizontalRule(Modifier.padding(horizontal = 14.dp))
        WeeklyGoal(state, onGoal, short)
    }
}

@Composable
private fun WeeklyGoal(state: HomeState, onGoal: () -> Unit, short: Boolean) {
    val unit = state.unit
    val meters = state.week.summary.distanceM
    Column(
        Modifier.fillMaxWidth().clickable(role = Role.Button, onClickLabel = "Change weekly goal", onClick = onGoal).padding(horizontal = 16.dp, vertical = if (short) 9.dp else 12.dp),
        verticalArrangement = Arrangement.spacedBy(if (short) 6.dp else 9.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(AppIcons.TargetArrow, null, Modifier.size(18.dp), tint = Palette.Lime)
            if (state.weeklyGoalM > 0) {
                Text(if (meters >= state.weeklyGoalM) "Weekly goal reached" else "Weekly goal", Modifier.padding(start = 9.dp).weight(1f), style = AppType.rowTitle.copy(fontSize = 16.sp))
                Text("${Formats.distance(meters, unit, 1)} / ${Formats.goalDistance(state.weeklyGoalM, unit)} ${unit.distanceLabel}", style = AppType.rowBody.copy(fontSize = 15.sp), color = Palette.TextSecondary)
                Text("${(meters / state.weeklyGoalM * 100).toInt()}%", Modifier.padding(start = 10.dp), style = AppType.rowTitle.copy(fontSize = 16.sp))
            } else {
                Text("Set a weekly goal", Modifier.padding(start = 9.dp).weight(1f), style = AppType.rowTitle.copy(fontSize = 16.sp))
                Icon(AppIcons.ChevronRight, null, Modifier.size(19.dp))
            }
        }
        if (state.weeklyGoalM > 0) GoalBar(meters / state.weeklyGoalM, height = 7.dp)
    }
}

@Composable
private fun SmallStat(icon: ImageVector, value: String, label: String, modifier: Modifier) {
    Row(modifier.padding(horizontal = 6.dp).semantics(mergeDescendants = true) {}, horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically) {
        Icon(icon, null, Modifier.size(19.dp), tint = Palette.TextSecondary)
        Column(Modifier.padding(start = 8.dp).shrinkToFit()) {
            Text(value, style = AppType.rowTitle.copy(fontWeight = FontWeight.Bold), maxLines = 1, softWrap = false)
            Text(label, style = AppType.label.copy(fontSize = 13.sp, letterSpacing = 0.sp), color = Palette.TextSecondary, maxLines = 1, softWrap = false)
        }
    }
}

@Composable
private fun LatestCard(run: Activity, state: HomeState, extra: Dp, onClick: () -> Unit) {
    val unit = state.unit
    Row(
        Modifier.fillMaxWidth().height(IntrinsicSize.Min).card().clickable(role = Role.Button, onClickLabel = "Open activity", onClick = onClick).padding(start = 16.dp, end = 10.dp, top = 10.dp, bottom = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f).semantics(mergeDescendants = true) {}, verticalArrangement = Arrangement.spacedBy(9.dp + extra * 0.09f)) {
            Row(Modifier.shrinkToFit(), verticalAlignment = Alignment.CenterVertically) {
                Icon(run.type.icon, run.type.label, Modifier.size(20.dp))
                Text(Formats.day(run.date, state.today), Modifier.padding(start = 9.dp), style = AppType.small, maxLines = 1, softWrap = false)
            }
            Measurement(Formats.distance(run.distanceM, unit), unit.distanceLabel, 37.sp * (1 + extra.value / 240), unitSize = 28.sp, gap = 6.dp)
            Row(Modifier.shrinkToFit(), verticalAlignment = Alignment.CenterVertically) {
                Inline(AppIcons.Stopwatch, Formats.duration(run.movingMs))
                VerticalRule(17.dp, Modifier.padding(horizontal = 11.dp))
                if (run.type.isOnFoot) Inline(AppIcons.Gauge, "${Formats.pace(run.pace, unit)} ${unit.paceLabel}") else Inline(AppIcons.Gauge, "${Formats.speed(run.averageSpeedMps, unit)} ${unit.speedLabel}")
            }
            if (extra > 26.dp) Row(verticalAlignment = Alignment.CenterVertically) { Inline(AppIcons.Flame, "${Formats.calories(run.calories)} kcal") }
        }
        RouteThumbnail(run.route, state.latestMap, Modifier.padding(start = 10.dp).width(120.dp + extra * 0.55f).heightIn(min = 96.dp + extra).fillMaxHeight(), marker = true, stroke = 2.8.dp, description = "Map of the route")
    }
}

@Composable
private fun Inline(icon: ImageVector, text: String) {
    Icon(icon, null, Modifier.size(18.dp), tint = Palette.TextSecondary)
    Text(text, Modifier.padding(start = 7.dp), style = AppType.bodyStrong.copy(fontSize = 13.5.sp), maxLines = 1, softWrap = false)
}

/** Replaces START RUN while an activity is running or paused, so it can always be found again. */
@Composable
private fun ReturnBar(run: InProgress, unit: UnitSystem, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = 56.dp).clip(Shape.Pill).background(Palette.Lime).clickable(role = Role.Button, onClick = onClick).padding(horizontal = 24.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(if (run.paused) AppIcons.Pause else run.type.icon, null, Modifier.size(22.dp), tint = Palette.OnLime)
        Text(if (run.paused) "PAUSED" else run.type.inProgressLabel, Modifier.padding(start = 12.dp).weight(1f), style = AppType.button.copy(fontSize = 20.sp), color = Palette.OnLime)
        Text("${Formats.distance(run.distanceM, unit)} ${unit.distanceLabel}  ·  ${Formats.duration(run.movingMs)}", style = AppType.rowTitle.copy(fontWeight = FontWeight.Bold), color = Palette.OnLime)
        Icon(AppIcons.ChevronRight, null, Modifier.padding(start = 6.dp).size(20.dp), tint = Palette.OnLime)
    }
}
