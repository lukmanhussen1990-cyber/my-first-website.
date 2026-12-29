package com.imranrunner.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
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
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.components.BarChart
import com.imranrunner.app.ui.components.BarIcon
import com.imranrunner.app.ui.components.EmptyState
import com.imranrunner.app.ui.components.Measurement
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.ScreenPadding
import com.imranrunner.app.ui.components.Segmented
import com.imranrunner.app.ui.components.TitleBar
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.analysis.PeriodStats
import com.imranrunner.core.analysis.Statistics
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.RunRecord
import com.imranrunner.core.model.UnitSystem
import java.time.LocalDate
import java.time.YearMonth
import java.time.format.TextStyle
import java.util.Locale
import kotlin.math.abs
import kotlin.math.roundToInt

private enum class Period(val label: String) { WEEK("Week"), MONTH("Month"), YEAR("Year") }

/** Totals for any week, month or year, next to the one before it. */
@Composable
fun StatsScreen(records: List<RunRecord>, unit: UnitSystem, today: LocalDate, onBack: () -> Unit) {
    var period by remember { mutableStateOf(Period.WEEK) }
    var anchor by remember { mutableStateOf(today) }
    var type by remember { mutableStateOf<ActivityType?>(null) }
    val types = remember(records) { ActivityType.entries.filter { t -> records.any { it.type == t } } }
    val shown = remember(records, type) { if (type == null) records else records.filter { it.type == type } }

    fun stats(at: LocalDate): PeriodStats = when (period) {
        Period.WEEK -> Statistics.week(shown, at)
        Period.MONTH -> Statistics.month(shown, YearMonth.from(at))
        Period.YEAR -> Statistics.year(shown, at.year)
    }
    fun shift(at: LocalDate, by: Long): LocalDate = when (period) {
        Period.WEEK -> at.plusWeeks(by)
        Period.MONTH -> at.plusMonths(by)
        Period.YEAR -> at.plusYears(by)
    }
    val now = remember(shown, period, anchor) { stats(anchor) }
    val before = remember(shown, period, anchor) { stats(shift(anchor, -1)) }
    val isCurrent = when (period) {
        Period.WEEK -> Statistics.weekStart(anchor) == Statistics.weekStart(today)
        Period.MONTH -> YearMonth.from(anchor) == YearMonth.from(today)
        Period.YEAR -> anchor.year == today.year
    }
    val name = when (period) {
        Period.WEEK -> if (isCurrent) "This week" else Statistics.weekStart(anchor).let { "${Formats.shortDay(it).substringAfter(", ")} to ${Formats.shortDay(it.plusDays(6)).substringAfter(", ")}" }
        Period.MONTH -> Formats.month(YearMonth.from(anchor))
        Period.YEAR -> anchor.year.toString()
    }

    Column(Modifier.fillMaxSize().background(Palette.Background).topInset(), horizontalAlignment = Alignment.CenterHorizontally) {
        TitleBar("STATISTICS", onBack)
        Column(Modifier.widthIn(max = 640.dp).fillMaxWidth().weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = ScreenPadding)) {
            Segmented(Period.entries, period, { period = it; anchor = today }, { it.label })
            if (types.size > 1) Segmented(listOf<ActivityType?>(null) + types, type, { type = it }, { if (it == null) "All" else if (it == ActivityType.RUN) "Runs" else if (it == ActivityType.WALK) "Walks" else "Rides" }, Modifier.padding(top = 10.dp))
            Row(Modifier.fillMaxWidth().padding(top = 10.dp).height(50.dp).card(), verticalAlignment = Alignment.CenterVertically) {
                BarIcon(AppIcons.ChevronLeft, "Earlier", { anchor = shift(anchor, -1) })
                Text(name, Modifier.weight(1f), style = AppType.rowTitle, textAlign = TextAlign.Center)
                BarIcon(AppIcons.ChevronRight, "Later", { anchor = minOf(shift(anchor, 1), today) }, enabled = !isCurrent)
            }
            if (records.isEmpty()) {
                EmptyState(AppIcons.TrendingUp, "Nothing to add up yet", "Weekly, monthly and yearly totals appear as soon as you save a run.", Modifier.padding(top = 12.dp).card())
                return@Column
            }
            Column(Modifier.padding(top = 12.dp).card().padding(14.dp)) {
                Text("DISTANCE", style = AppType.caps.copy(fontWeight = FontWeight.Medium, fontSize = 12.5.sp), color = Palette.TextSecondary)
                Row(Modifier.fillMaxWidth().padding(top = 8.dp), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.Bottom) {
                    Measurement(Formats.distance(now.summary.distanceM, unit), unit.distanceLabel, 50.sp, Modifier.weight(1f, fill = false), unitSize = 24.sp, gap = 5.dp)
                    Change(now.summary.distanceM, before.summary.distanceM, "last ${period.label.lowercase()}", isCurrent)
                }
                BarChart(
                    now.barsM,
                    xLabel = { i ->
                        when (period) {
                            Period.WEEK -> Statistics.weekStart(anchor).plusDays(i.toLong()).dayOfWeek.getDisplayName(TextStyle.SHORT, Locale.ENGLISH)
                            Period.MONTH -> if (i == 0 || (i + 1) % 5 == 0 && i + 1 < now.barsM.size) "${i + 1}" else null
                            Period.YEAR -> java.time.Month.of(i + 1).getDisplayName(TextStyle.NARROW, Locale.ENGLISH)
                        }
                    },
                    readout = { i ->
                        val at = when (period) {
                            Period.WEEK -> Formats.shortDay(Statistics.weekStart(anchor).plusDays(i.toLong()))
                            Period.MONTH -> Formats.shortDay(YearMonth.from(anchor).atDay(i + 1))
                            Period.YEAR -> Formats.month(YearMonth.of(anchor.year, i + 1))
                        }
                        "$at   ${Formats.distance(now.barsM[i], unit)} ${unit.distanceLabel}"
                    },
                    formatY = { v -> unit.toUnits(v).let { u -> if (abs(u - u.roundToInt()) < 0.05) u.roundToInt().toString() else String.format(Locale.US, "%.1f", u) } },
                    description = "Distance per ${if (period == Period.YEAR) "month" else "day"}, $name, ${Formats.distance(now.summary.distanceM, unit)} ${unit.spokenPlural} in total",
                    unitSize = unit.metersPerUnit,
                    modifier = Modifier.padding(top = 10.dp),
                )
            }
            val s = now.summary
            val b = before.summary.takeIf { it.count > 0 }
            Column(Modifier.padding(top = 12.dp).card()) {
                Total(AppIcons.Runner, if (type == null && types.size > 1) "Activities" else if (type == ActivityType.CYCLE) "Rides" else if (type == ActivityType.WALK) "Walks" else "Runs", s.count.toString(), b?.count?.toString())
                RowDivider()
                Total(AppIcons.Stopwatch, "Moving time", Formats.duration(s.movingMs), b?.let { Formats.duration(it.movingMs) })
                RowDivider()
                if (type == ActivityType.CYCLE) Total(AppIcons.Gauge, "Average speed", "${Formats.speed(s.averageSpeedMps, unit)} ${unit.speedLabel}", b?.let { Formats.speed(it.averageSpeedMps, unit) })
                else Total(AppIcons.Gauge, "Average pace", "${Formats.pace(s.paceSecPerKm, unit)} ${unit.paceLabel}", b?.let { Formats.pace(it.paceSecPerKm, unit) })
                RowDivider()
                Total(AppIcons.Flame, "Calories", "${Formats.calories(s.calories)} kcal", b?.let { Formats.calories(it.calories) })
                RowDivider()
                Total(AppIcons.Mountain, "Elevation gain", "${Formats.elevation(s.elevationGainM, unit)} ${unit.elevationLabel}", b?.let { Formats.elevation(it.elevationGainM, unit) })
            }
            val current = remember(shown, today) { Statistics.currentStreak(shown, today) }
            val longest = remember(shown) { Statistics.longestStreak(shown) }
            Column(Modifier.padding(top = 12.dp).card()) {
                Total(AppIcons.Bolt, "Streak", days(current), "best ${days(longest)}", before = false)
            }
            Spacer(Modifier.height(24.dp).bottomInset())
        }
    }
}

private fun days(n: Int) = if (n == 1) "1 day" else "$n days"

@Composable
private fun Change(now: Double, before: Double, than: String, running: Boolean) {
    if (before < 10) return
    val percent = ((now - before) / before * 100).roundToInt()
    Column(Modifier.padding(bottom = 4.dp), horizontalAlignment = Alignment.End) {
        Text(if (percent >= 0) "+$percent%" else "−${-percent}%", style = AppType.rowTitle)
        Text(if (running) "so far, vs $than" else "vs the one before", style = AppType.rowBody.copy(fontSize = 14.sp), color = Palette.TextSecondary)
    }
}

@Composable
private fun Total(icon: ImageVector, label: String, value: String, previous: String?, before: Boolean = true) {
    Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp).semantics(mergeDescendants = true) {}, verticalAlignment = Alignment.CenterVertically) {
        Icon(icon, null, Modifier.size(22.dp), tint = Palette.TextSecondary)
        Text(label, Modifier.weight(1f).padding(start = 14.dp), style = AppType.rowBody.copy(fontSize = 17.sp))
        Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(1.dp)) {
            Text(value, style = AppType.rowTitle.copy(fontWeight = FontWeight.Bold))
            if (previous != null) Text(if (before) "before $previous" else previous, style = AppType.rowBody.copy(fontSize = 14.sp), color = Palette.TextSecondary)
        }
    }
}
