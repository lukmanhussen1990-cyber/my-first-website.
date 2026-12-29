package com.imranrunner.app.ui.screens

import androidx.compose.animation.animateContentSize
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.coerceIn
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.Activity
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.AppTextField
import com.imranrunner.app.ui.components.BarIcon
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.BrandHeader
import com.imranrunner.app.ui.components.ButtonLook
import com.imranrunner.app.ui.components.ButtonPair
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.ChoiceCard
import com.imranrunner.app.ui.components.CircleButton
import com.imranrunner.app.ui.components.ConfirmDialog
import com.imranrunner.app.ui.components.GraphPoint
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.LineGraph
import com.imranrunner.app.ui.components.LinkRow
import com.imranrunner.app.ui.components.Metric
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.ScreenPadding
import com.imranrunner.app.ui.components.SectionTitle
import com.imranrunner.app.ui.components.Segmented
import com.imranrunner.app.ui.components.ShareRow
import com.imranrunner.app.ui.components.VerticalRule
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.components.icon
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.PlatformBackHandler
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.analysis.Achievement
import com.imranrunner.core.analysis.HeartRateZone
import com.imranrunner.core.analysis.RecordImprovement
import com.imranrunner.core.analysis.RecordKind
import com.imranrunner.core.analysis.SeriesPoint
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.Split
import com.imranrunner.core.model.UnitSystem
import kotlin.math.max

/** What the recorded points of one activity say; loaded after the page itself is on screen. */
@Immutable
data class ActivityDetails(
    val splits: List<Split> = emptyList(),
    val series: List<SeriesPoint> = emptyList(),
    /** Share of moving time per heart-rate zone, or empty without a sensor. */
    val zones: List<Pair<HeartRateZone, Long>> = emptyList(),
)

@Immutable
data class ActivityState(
    val activity: Activity,
    val details: ActivityDetails? = null,
    val unit: UnitSystem = UnitSystem.METRIC,
    val records: List<RecordImprovement> = emptyList(),
    val achievements: List<Achievement> = emptyList(),
    val busy: Boolean = false,
)

class ActivityActions(
    val onBack: () -> Unit = {},
    val onSave: () -> Unit = {},
    val onEdit: (title: String, notes: String, type: ActivityType) -> Unit = { _, _, _ -> },
    val onDelete: () -> Unit = {},
    val onShare: () -> Unit = {},
    val onExportGpx: () -> Unit = {},
    val onMap: () -> Unit = {},
    val onPremium: () -> Unit = {},
)

/** The summary after a run and the details of a saved one: the same page, with SAVE RUN only while it is new. */
@Composable
fun ActivityScreen(state: ActivityState, actions: ActivityActions, map: @Composable (Modifier) -> Unit) {
    val run = state.activity
    val unit = state.unit
    var menu by remember { mutableStateOf(false) }
    var editing by remember { mutableStateOf(false) }
    var deleting by remember { mutableStateOf(false) }
    var leaving by remember { mutableStateOf(false) }
    fun back() = if (run.saved) actions.onBack() else leaving = true
    PlatformBackHandler(true) { back() }
    BoxWithConstraints(Modifier.fillMaxSize().background(Palette.Background).topInset(), contentAlignment = Alignment.TopCenter) {
        // Small phones still show the first splits without scrolling.
        val roomy = maxHeight > 740.dp
        val mapHeight = if (roomy) (maxHeight * 0.29f).coerceIn(200.dp, 340.dp) else (maxHeight * 0.23f).coerceAtLeast(140.dp)
        Column(Modifier.widthIn(max = 680.dp).fillMaxSize()) {
            BrandHeader(actions.onPremium, onBack = { back() }) { BarIcon(AppIcons.More, "More options", { menu = true }) }
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) {
                Header(run) { editing = true }
                Box(Modifier.padding(horizontal = 12.dp).padding(top = if (roomy) 12.dp else 8.dp).fillMaxWidth().height(mapHeight).card(color = Palette.MapLand)) {
                    map(Modifier.fillMaxSize())
                    CircleButton(AppIcons.Open, "Open the map full screen", actions.onMap, Modifier.align(Alignment.TopEnd).padding(9.dp), size = 40.dp, iconSize = 17.dp, color = Color(0xE60A0A0A))
                }
                Row(Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = if (roomy) 14.dp else 10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Metric(AppIcons.RoutePin, Formats.distance(run.distanceM, unit), unit.distanceLabel, "DISTANCE", Modifier.weight(1f), valueSize = 29.sp)
                    VerticalRule(56.dp)
                    Metric(AppIcons.Stopwatch, Formats.duration(run.movingMs), null, "TIME", Modifier.weight(1f), valueSize = 29.sp)
                    VerticalRule(56.dp)
                    if (run.type.isOnFoot) Metric(AppIcons.Gauge, Formats.pace(run.pace, unit), unit.paceLabel, "PACE", Modifier.weight(1f), valueSize = 29.sp)
                    else Metric(AppIcons.Gauge, Formats.speed(run.averageSpeedMps, unit), unit.speedLabel, "AVG SPEED", Modifier.weight(1f), valueSize = 29.sp)
                }
                Column(Modifier.padding(horizontal = ScreenPadding), verticalArrangement = Arrangement.spacedBy(if (roomy) 22.dp else 16.dp)) {
                    if (state.records.isNotEmpty() || state.achievements.isNotEmpty()) Rewards(state)
                    Splits(state)
                    MoreNumbers(run, unit)
                    Graphs(state)
                    if (run.laps.isNotEmpty()) Laps(run, unit)
                    Notes(run) { editing = true }
                }
                Spacer(Modifier.height(24.dp))
                if (run.saved) Box(Modifier.bottomInset())
            }
            if (!run.saved) {
                Box(Modifier.background(Palette.Background).bottomInset().padding(horizontal = ScreenPadding, vertical = 14.dp)) {
                    BigButton(if (run.type == ActivityType.RUN) "SAVE RUN" else "SAVE ACTIVITY", actions.onSave, Modifier.fillMaxWidth(), icon = AppIcons.Save, iconSize = 24.dp, look = ButtonLook.UPRIGHT, minHeight = 58.dp, busy = state.busy)
                }
            }
        }
    }

    AppSheet(menu, { menu = false }, run.title) {
        CardGroup {
            LinkRow("Share image", { menu = false; actions.onShare() }, body = "A story-sized picture of your route and numbers", icon = AppIcons.Share)
            RowDivider()
            LinkRow("Export GPX file", { menu = false; actions.onExportGpx() }, body = "For Strava, Garmin Connect, Komoot and others", icon = AppIcons.Download)
            RowDivider()
            LinkRow("Edit title, notes and type", { menu = false; editing = true }, icon = AppIcons.Pencil)
            RowDivider()
            LinkRow(if (run.saved) "Delete activity" else "Discard activity", { menu = false; deleting = true }, icon = AppIcons.Trash, tint = Palette.Danger, titleColor = Palette.Danger)
        }
    }
    AppSheet(editing, { editing = false }, "Edit activity") { ActivityEditor(run) { title, notes, type -> editing = false; actions.onEdit(title, notes, type) } }
    ConfirmDialog(
        deleting,
        if (run.saved) "Delete this activity?" else "Discard this activity?",
        "The route and all its numbers are removed from this phone, and records and achievements it earned are taken back. This cannot be undone.",
        if (run.saved) "DELETE" else "DISCARD",
        { deleting = false; actions.onDelete() },
        { deleting = false },
        dismiss = "KEEP",
        danger = true,
        icon = AppIcons.Trash,
    )
    ConfirmDialog(
        leaving,
        "Save this activity?",
        "It is not in your history yet.",
        "SAVE",
        { leaving = false; actions.onSave() },
        { leaving = false },
        dismiss = "NOT YET",
        icon = AppIcons.Save,
    )
}

@Composable
private fun Header(run: Activity, onEdit: () -> Unit) {
    Row(Modifier.fillMaxWidth().padding(start = 20.dp, end = 8.dp, top = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(run.title, Modifier.semantics { heading() }, style = AppType.screenTitle, maxLines = 2, overflow = TextOverflow.Ellipsis)
            Text(Formats.dayAndTime(run.startedAt), Modifier.padding(top = 2.dp), style = AppType.rowBody, color = Palette.TextSecondary)
        }
        BarIcon(AppIcons.Pencil, "Edit title and notes", onEdit, size = 20.dp)
    }
}

/** A lime-edged list of what this run beat. */
@Composable
private fun Rewards(state: ActivityState) {
    Column(Modifier.fillMaxWidth().card(border = Palette.Lime.copy(alpha = 0.7f)).padding(horizontal = 16.dp, vertical = 13.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        state.records.forEach { r ->
            RewardRow(AppIcons.Trophy, r.kind.label, recordValue(r.kind, r.value, state.unit) + (r.previous?.let { "   was ${recordValue(r.kind, it, state.unit)}" } ?: ""))
        }
        state.achievements.forEach { a -> RewardRow(AppIcons.Medal, a.title, a.description) }
    }
}

@Composable
private fun RewardRow(icon: ImageVector, title: String, body: String) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Icon(icon, null, Modifier.size(23.dp), tint = Palette.Lime)
        Column(Modifier.padding(start = 14.dp)) {
            Text(title, style = AppType.rowTitle)
            Text(body, style = AppType.rowBody.copy(fontSize = 15.sp), color = Palette.TextSecondary)
        }
    }
}

fun recordValue(kind: RecordKind, value: Double, unit: UnitSystem): String = when (kind) {
    is RecordKind.Fastest, RecordKind.LongestDuration -> Formats.duration(value.toLong())
    RecordKind.LongestDistance -> "${Formats.distance(value, unit)} ${unit.distanceLabel}"
    RecordKind.MostElevation -> "${Formats.elevation(value, unit)} ${unit.elevationLabel}"
}

@Composable
private fun Splits(state: ActivityState) {
    val unit = state.unit
    val details = state.details
    val onFoot = state.activity.type.isOnFoot
    Column {
        SectionTitle("Splits")
        when {
            details == null -> Loading()
            details.splits.isEmpty() -> Text("Too short for splits.", Modifier.padding(top = 6.dp), style = AppType.small, color = Palette.TextSecondary)
            else -> {
                var all by remember { mutableStateOf(false) }
                val full = details.splits.filter { !it.isPartial }
                val fastest = if (full.size > 1) full.minBy { it.paceSecPerKm } else null
                TableRow(listOf(unit.distanceLabel.uppercase(), "TIME", if (onFoot) "PACE" else "SPEED"), header = true)
                Column(Modifier.animateContentSize()) {
                    (if (all || details.splits.size <= 12) details.splits else details.splits.take(10)).forEachIndexed { i, s ->
                        TableRow(
                            listOf(
                                if (s.isPartial) Formats.distance(s.distanceM, unit) else s.index.toString(),
                                split(s.movingMs),
                                if (onFoot) "${Formats.pace(s.paceSecPerKm, unit)} ${unit.paceLabel}" else "${Formats.speed(1_000 / s.paceSecPerKm, unit)} ${unit.speedLabel}",
                            ),
                            striped = i % 2 == 0,
                            best = s === fastest,
                        )
                    }
                }
                if (details.splits.size > 12) GreyButton(if (all) "SHOW FEWER" else "SHOW ALL ${details.splits.size}", { all = !all }, Modifier.padding(top = 10.dp).fillMaxWidth(), minHeight = 46.dp)
            }
        }
    }
}

/** Splits read "5:00", without the leading zero of a clock. */
private fun split(ms: Long): String = Formats.duration(ms).removePrefix("0")

@Composable
private fun TableRow(cells: List<String>, header: Boolean = false, striped: Boolean = false, best: Boolean = false) {
    Row(
        Modifier.fillMaxWidth().clip(Shape.Small).background(if (striped) Palette.RowStripe else Color.Transparent).heightIn(min = if (header) 26.dp else 31.dp).padding(horizontal = 6.dp).semantics(mergeDescendants = true) {},
        verticalAlignment = Alignment.CenterVertically,
    ) {
        cells.forEachIndexed { i, text ->
            Text(
                text,
                Modifier.weight(if (i == 0) 0.72f else 1f),
                style = if (header) AppType.label.copy(fontSize = 14.sp) else AppType.rowTitle.copy(fontFeatureSettings = "tnum"),
                textAlign = TextAlign.Center,
                maxLines = 1,
            )
        }
        Box(Modifier.size(20.dp)) { if (best) Icon(AppIcons.Bolt, "Fastest", Modifier.size(17.dp).align(Alignment.Center), tint = Palette.Lime) }
    }
}

@Composable
private fun MoreNumbers(run: Activity, unit: UnitSystem) {
    val cells = buildList {
        add(Triple(AppIcons.Flame, "${Formats.calories(run.calories)} kcal", "Calories"))
        add(Triple(AppIcons.Mountain, "${Formats.elevation(run.elevationGainM, unit)} ${unit.elevationLabel}", "Elevation gain"))
        add(Triple(AppIcons.Bolt, "${Formats.speed(run.maxSpeedMps, unit)} ${unit.speedLabel}", "Max speed"))
        add(Triple(AppIcons.Clock, Formats.duration(run.elapsedMs), "Elapsed time"))
        if (run.type.isOnFoot) add(Triple(AppIcons.TrendingUp, "${Formats.speed(run.averageSpeedMps, unit)} ${unit.speedLabel}", "Average speed"))
        run.averageHeartRate?.let { add(Triple(AppIcons.Heart, "$it bpm", "Average heart rate")) }
        run.maxHeartRate?.let { add(Triple(AppIcons.HeartPulse, "$it bpm", "Highest heart rate")) }
        run.steps?.let { add(Triple(AppIcons.Steps, Formats.grouped(it.toLong()), "Steps")) }
        run.cadence?.let { add(Triple(AppIcons.Cadence, "$it spm", "Cadence")) }
    }
    Column {
        SectionTitle("Details")
        Column(Modifier.padding(top = 8.dp).card()) {
            cells.chunked(2).forEachIndexed { i, pair ->
                if (i > 0) RowDivider()
                Row(Modifier.fillMaxWidth().padding(vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {
                    pair.forEach { (icon, value, label) -> DetailCell(icon, value, label, Modifier.weight(1f)) }
                    if (pair.size == 1) Spacer(Modifier.weight(1f))
                }
            }
        }
    }
}

@Composable
private fun DetailCell(icon: ImageVector, value: String, label: String, modifier: Modifier) {
    Row(modifier.padding(start = 14.dp, end = 6.dp).semantics(mergeDescendants = true) {}, verticalAlignment = Alignment.CenterVertically) {
        Icon(icon, null, Modifier.size(21.dp), tint = Palette.TextSecondary)
        Column(Modifier.padding(start = 12.dp)) {
            Text(value, style = AppType.rowTitle.copy(fontWeight = FontWeight.Bold), maxLines = 1)
            Text(label, style = AppType.rowBody.copy(fontSize = 14.sp), color = Palette.TextSecondary, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

private enum class Graph(val label: String) { PACE("Pace"), SPEED("Speed"), CLIMB("Elevation"), HEART("Heart") }

@Composable
private fun Graphs(state: ActivityState) {
    val series = state.details?.series ?: return
    if (series.size < 4) return
    val unit = state.unit
    val run = state.activity
    val available = buildList {
        if (run.type.isOnFoot) add(Graph.PACE)
        add(Graph.SPEED)
        if (series.count { it.altitudeM != null } > series.size / 2) add(Graph.CLIMB)
        if (series.count { it.heartRate != null } > series.size / 2) add(Graph.HEART)
    }
    var graph by remember { mutableStateOf(available.first()) }
    if (graph !in available) graph = available.first()
    fun spot(m: Double) = "${Formats.distance(m, unit)} ${unit.distanceLabel}"
    Column {
        SectionTitle("Graphs")
        if (available.size > 1) Segmented(available, graph, { graph = it }, { it.label }, Modifier.padding(top = 8.dp))
        Column(Modifier.padding(top = 10.dp).card().padding(horizontal = 12.dp, vertical = 12.dp)) {
            when (graph) {
                Graph.PACE -> {
                    // Standing still has no pace; the slowest walk marks the end of the scale.
                    val points = series.map { GraphPoint(it.distanceM, 1_000 / max(it.speedMps, 0.55) * unit.metersPerUnit / 1_000) }
                    GraphHeader("Pace", "Average ${Formats.pace(run.pace, unit)} ${unit.paceLabel}")
                    LineGraph(points, unit.metersPerUnit, { clock(it) }, { "${clock(it.y)} ${unit.paceLabel}  at ${spot(it.x)}" }, "Pace over distance, average ${Formats.pace(run.pace, unit)} ${unit.paceLabel}", inverted = true, time = true, minimumSpan = 60.0, average = run.pace?.let { it * unit.metersPerUnit / 1_000 })
                }
                Graph.SPEED -> {
                    val points = series.map { GraphPoint(it.distanceM, it.speedMps * 3_600 / unit.metersPerUnit) }
                    val average = run.averageSpeedMps * 3_600 / unit.metersPerUnit
                    GraphHeader("Speed", "Average ${Formats.speed(run.averageSpeedMps, unit)} ${unit.speedLabel}")
                    LineGraph(points, unit.metersPerUnit, { short(it) }, { "${one(it.y)} ${unit.speedLabel}  at ${spot(it.x)}" }, "Speed over distance, average ${Formats.speed(run.averageSpeedMps, unit)} ${unit.speedLabel}", minimumSpan = 3.0, average = average)
                }
                Graph.CLIMB -> {
                    val points = series.mapNotNull { p -> p.altitudeM?.let { GraphPoint(p.distanceM, unit.elevation(it)) } }
                    GraphHeader("Elevation", "Gain ${Formats.elevation(run.elevationGainM, unit)} ${unit.elevationLabel}")
                    LineGraph(points, unit.metersPerUnit, { short(it) }, { "${short(it.y)} ${unit.elevationLabel}  at ${spot(it.x)}" }, "Elevation over distance, gain ${Formats.elevation(run.elevationGainM, unit)} ${unit.elevationLabel}", minimumSpan = 20.0)
                }
                Graph.HEART -> {
                    val points = series.mapNotNull { p -> p.heartRate?.let { GraphPoint(p.distanceM, it.toDouble()) } }
                    GraphHeader("Heart rate", run.averageHeartRate?.let { "Average $it bpm" } ?: "")
                    LineGraph(points, unit.metersPerUnit, { short(it) }, { "${short(it.y)} bpm  at ${spot(it.x)}" }, "Heart rate over distance", minimumSpan = 30.0, average = run.averageHeartRate?.toDouble())
                }
            }
            Text(unit.spokenPlural, Modifier.fillMaxWidth().padding(top = 2.dp), style = AppType.tiny.copy(fontSize = 10.sp), color = Palette.TextSecondary, textAlign = TextAlign.Center)
        }
        val zones = state.details.zones
        if (graph == Graph.HEART && zones.isNotEmpty()) {
            val total = zones.sumOf { it.second }.coerceAtLeast(1)
            Column(Modifier.padding(top = 10.dp).card().padding(14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
                zones.reversed().forEachIndexed { i, (zone, ms) -> ShareRow(zone.label, "${Formats.duration(ms)}   ${(ms * 100.0 / total).toInt()}%", ms.toFloat() / total, strength = 1f - i * 0.17f) }
            }
        }
    }
}

private fun clock(seconds: Double): String = Formats.duration((seconds * 1_000).toLong()).removePrefix("0")
private fun one(v: Double) = String.format(java.util.Locale.US, "%.1f", v)
private fun short(v: Double) = if (v == kotlin.math.floor(v)) v.toLong().toString() else if (kotlin.math.abs(v) >= 100) Math.round(v).toString() else one(v)

@Composable
private fun GraphHeader(title: String, detail: String) {
    Row(Modifier.fillMaxWidth().padding(bottom = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(title, Modifier.weight(1f), style = AppType.rowTitle)
        Box(Modifier.padding(end = 7.dp)) { if (detail.startsWith("Average")) Text("- -", style = AppType.rowTitle, color = Palette.TextSecondary) }
        Text(detail, style = AppType.rowBody, color = Palette.TextSecondary)
    }
}

@Composable
private fun Laps(run: Activity, unit: UnitSystem) {
    Column {
        SectionTitle("Laps")
        TableRow(listOf("LAP", "DISTANCE", "TIME", if (run.type.isOnFoot) "PACE" else "SPEED"), header = true)
        run.laps.forEachIndexed { i, lap ->
            TableRow(
                listOf(
                    lap.index.toString(), "${Formats.distance(lap.distanceM, unit)} ${unit.distanceLabel}", split(lap.movingMs),
                    if (run.type.isOnFoot) Formats.pace(lap.paceSecPerKm, unit) else Formats.speed(lap.distanceM * 1_000 / lap.movingMs.coerceAtLeast(1), unit),
                ),
                striped = i % 2 == 0,
            )
        }
    }
}

@Composable
private fun Notes(run: Activity, onEdit: () -> Unit) {
    Column {
        SectionTitle("Notes")
        Row(
            Modifier.padding(top = 8.dp).fillMaxWidth().card().clickable(role = Role.Button, onClickLabel = "Edit notes", onClick = onEdit).heightIn(min = 56.dp).padding(horizontal = 16.dp, vertical = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(run.notes.ifBlank { "How did it feel?" }, Modifier.weight(1f), style = AppType.body, color = if (run.notes.isBlank()) Palette.TextSecondary else Palette.Text)
            Icon(AppIcons.Pencil, null, Modifier.padding(start = 12.dp).size(18.dp), tint = Palette.TextSecondary)
        }
    }
}

@Composable
private fun Loading(height: Dp = 120.dp) = Box(Modifier.fillMaxWidth().height(height).semantics { contentDescription = "Loading" }, contentAlignment = Alignment.Center) {
    CircularProgressIndicator(Modifier.size(26.dp), color = Palette.Lime, strokeWidth = 2.5.dp)
}

@Composable
internal fun ColumnScope.ActivityEditor(run: Activity, onDone: (String, String, ActivityType) -> Unit) {
    var title by remember { mutableStateOf(run.title) }
    var notes by remember { mutableStateOf(run.notes) }
    var type by remember { mutableStateOf(run.type) }
    AppTextField(title, { title = it }, "Title", placeholder = Formats.defaultTitle(type, run.startedAt), keyboard = KeyboardOptions(capitalization = KeyboardCapitalization.Sentences))
    AppTextField(notes, { notes = it }, "Notes", Modifier.padding(top = 12.dp), placeholder = "How did it feel?", singleLine = false, minLines = 4, maxLength = 2_000, keyboard = KeyboardOptions(capitalization = KeyboardCapitalization.Sentences))
    Column(Modifier.padding(top = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        ActivityType.entries.forEach { t -> ChoiceCard(t.label, t == type, { type = t }, icon = t.icon) }
    }
    BigButton("DONE", { onDone(title.trim().ifEmpty { Formats.defaultTitle(type, run.startedAt) }, notes.trim(), type) }, Modifier.padding(top = 18.dp).fillMaxWidth())
}
