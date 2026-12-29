package com.imranrunner.app.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.onClick
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.Activity
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.AppTextField
import com.imranrunner.app.ui.components.BarIcon
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.BrandHeader
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.Chip
import com.imranrunner.app.ui.components.ConfirmDialog
import com.imranrunner.app.ui.components.EmptyState
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.HorizontalRule
import com.imranrunner.app.ui.components.LinkRow
import com.imranrunner.app.ui.components.Measurement
import com.imranrunner.app.ui.components.RouteThumbnail
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.ScreenPadding
import com.imranrunner.app.ui.components.TextAction
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.components.icon
import com.imranrunner.app.ui.components.shrinkToFit
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.PlatformBackHandler
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.analysis.PeriodSummary
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.UnitSystem
import java.time.LocalDate
import java.time.YearMonth

enum class HistorySort(val label: String) { NEWEST("Newest"), OLDEST("Oldest"), LONGEST("Longest"), FASTEST("Fastest") }

@Immutable
data class HistoryFilter(
    val query: String = "",
    val type: ActivityType? = null,
    /** Whole distance units; 0 is any distance. */
    val atLeast: Int = 0,
    val sort: HistorySort = HistorySort.NEWEST,
) {
    /** While anything is set, the list covers all time instead of one month. */
    val isActive: Boolean get() = query.isNotBlank() || type != null || atLeast > 0 || sort != HistorySort.NEWEST

    fun apply(all: List<Activity>, unit: UnitSystem): List<Activity> {
        val words = query.trim().lowercase().split(' ').filter { it.isNotEmpty() }
        val found = all.filter { a ->
            (type == null || a.type == type) && a.distanceM >= unit.toMeters(atLeast.toDouble()) - 1 && words.all { w ->
                a.title.lowercase().contains(w) || a.notes.lowercase().contains(w) || Formats.day(a.date, LocalDate.MIN).lowercase().contains(w) || Formats.month(YearMonth.from(a.date)).lowercase().contains(w) || a.type.label.lowercase().contains(w)
            }
        }
        return when (sort) {
            HistorySort.NEWEST -> found.sortedByDescending { it.startedAtMs }
            HistorySort.OLDEST -> found.sortedBy { it.startedAtMs }
            HistorySort.LONGEST -> found.sortedByDescending { it.distanceM }
            HistorySort.FASTEST -> found.sortedBy { it.pace ?: Double.MAX_VALUE }
        }
    }
}

@Immutable
data class HistoryState(
    val month: YearMonth,
    val today: LocalDate = LocalDate.now(),
    val unit: UnitSystem = UnitSystem.METRIC,
    /** Everything saved, newest first. */
    val all: List<Activity> = emptyList(),
    val filter: HistoryFilter = HistoryFilter(),
    val loading: Boolean = false,
)

class HistoryActions(
    val onMonth: (YearMonth) -> Unit = {},
    val onFilter: (HistoryFilter) -> Unit = {},
    val onStatistics: () -> Unit = {},
    val onOpen: (Activity) -> Unit = {},
    val onEdit: (Activity, String, String, ActivityType) -> Unit = { _, _, _, _ -> },
    val onShare: (Activity) -> Unit = {},
    val onExportGpx: (Activity) -> Unit = {},
    val onDelete: (Activity) -> Unit = {},
    val onExportAll: () -> Unit = {},
    val onStart: () -> Unit = {},
    val onPremium: () -> Unit = {},
)

@Composable
fun HistoryScreen(state: HistoryState, actions: HistoryActions, mapOf: @Composable (Activity) -> ImageBitmap?) {
    val unit = state.unit
    val filter = state.filter
    var calendar by remember { mutableStateOf(false) }
    var day by remember(state.month) { mutableStateOf<LocalDate?>(null) }
    var searching by remember { mutableStateOf(filter.query.isNotEmpty()) }
    var filtering by remember { mutableStateOf(false) }
    var menu by remember { mutableStateOf(false) }
    var picked by remember { mutableStateOf<Activity?>(null) }
    var pickedOpen by remember { mutableStateOf(false) }
    var editing by remember { mutableStateOf(false) }
    var deleting by remember { mutableStateOf(false) }

    val inMonth = remember(state.all, state.month) { state.all.filter { YearMonth.from(it.date) == state.month }.sortedByDescending { it.startedAtMs } }
    val shown = remember(state.all, inMonth, filter, day, unit) { if (filter.isActive) filter.apply(state.all, unit) else if (day != null) inMonth.filter { it.date == day } else inMonth }
    val list = rememberLazyListState()
    LaunchedEffect(state.month) { list.scrollToItem(0) }
    fun closeSearch() { searching = false; actions.onFilter(HistoryFilter()) }
    PlatformBackHandler(searching || filter.isActive || day != null) { if (day != null) day = null else closeSearch() }

    BoxWithConstraints(Modifier.fillMaxSize().background(Palette.Background).topInset(), contentAlignment = Alignment.TopCenter) {
        val columns = if (maxWidth < 350.dp) Columns.TIGHT else if (maxWidth < 480.dp) Columns.PHONE else Columns.WIDE
        Column(Modifier.widthIn(max = 760.dp).fillMaxSize()) {
            BrandHeader(actions.onPremium) { BarIcon(AppIcons.More, "More options", { menu = true }) }
            LazyColumn(Modifier.weight(1f).fillMaxWidth(), list, contentPadding = PaddingValues(start = ScreenPadding, end = ScreenPadding, bottom = 20.dp)) {
                item(key = "title") {
                    Row(Modifier.fillMaxWidth().padding(start = 4.dp, bottom = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text("History", Modifier.weight(1f).semantics { heading() }, style = AppType.screenTitle.copy(fontSize = 29.sp))
                        BarIcon(AppIcons.Search, "Search activities", { if (searching) closeSearch() else searching = true }, tint = if (searching) Palette.Lime else Palette.Text, size = 22.dp)
                        BarIcon(AppIcons.Filter, "Filter and sort", { filtering = true }, tint = if (filter.type != null || filter.atLeast > 0 || filter.sort != HistorySort.NEWEST) Palette.Lime else Palette.Text, size = 22.dp)
                        BarIcon(AppIcons.TrendingUp, "Statistics", actions.onStatistics, size = 22.dp)
                    }
                }
                if (searching) {
                    item(key = "search") {
                        AppTextField(
                            filter.query, { actions.onFilter(filter.copy(query = it)) }, "Search", Modifier.padding(bottom = 10.dp), placeholder = "Title, note, month or day",
                            leading = AppIcons.Search, keyboard = KeyboardOptions(imeAction = ImeAction.Search), trailing = { BarIcon(AppIcons.Close, "Close search", { closeSearch() }, size = 20.dp) },
                        )
                    }
                }
                if (filter.isActive) {
                    item(key = "found") { FoundBar(shown, filter, unit, actions.onFilter) }
                } else {
                    item(key = "month") {
                        MonthBar(state.month, state.today, calendar, { calendar = !calendar }, actions.onMonth)
                        AnimatedVisibility(calendar, enter = expandVertically() + fadeIn(), exit = shrinkVertically() + fadeOut()) {
                            MonthCalendar(state.month, state.today, inMonth, day, unit, Modifier.padding(top = 10.dp)) { d -> day = if (day == d) null else d }
                        }
                        MonthCards(PeriodSummary.of(inMonth.map { it.record }), inMonth, unit)
                        if (day != null) Chip(Formats.shortDay(day!!), true, { day = null }, Modifier.padding(bottom = 10.dp), icon = AppIcons.Close)
                    }
                }
                if (shown.isEmpty() && !state.loading) {
                    item(key = "empty") { Nothing(state, inMonth, actions) }
                }
                itemsIndexed(shown, key = { _, a -> a.id }) { i, a ->
                    ActivityRow(a, state, mapOf(a), columns, first = i == 0, last = i == shown.lastIndex, onClick = { actions.onOpen(a) }, onMenu = { picked = a; pickedOpen = true })
                }
            }
        }
    }

    AppSheet(menu, { menu = false }, "History") {
        CardGroup {
            LinkRow("Statistics", { menu = false; actions.onStatistics() }, body = "Weeks, months and years", icon = AppIcons.TrendingUp)
            RowDivider()
            LinkRow("Filter and sort", { menu = false; filtering = true }, icon = AppIcons.Filter)
            RowDivider()
            LinkRow("Go to this month", { menu = false; closeSearch(); actions.onMonth(YearMonth.from(state.today)) }, icon = AppIcons.Calendar)
            RowDivider()
            LinkRow("Export all as a table", { menu = false; actions.onExportAll() }, body = "A CSV file for Excel or Google Sheets", icon = AppIcons.Download, enabled = state.all.isNotEmpty())
        }
    }
    AppSheet(filtering, { filtering = false }, "Filter and sort") { FilterPanel(filter, unit, actions.onFilter) { filtering = false } }
    val a = picked
    if (a != null) {
        AppSheet(pickedOpen, { pickedOpen = false }, a.title) {
            Text("${Formats.dayAndTime(a.startedAt)}  ·  ${Formats.distance(a.distanceM, unit)} ${unit.distanceLabel}", Modifier.padding(bottom = 12.dp), style = AppType.rowBody, color = Palette.TextSecondary)
            CardGroup {
                LinkRow("Open", { pickedOpen = false; actions.onOpen(a) }, icon = AppIcons.Map)
                RowDivider()
                LinkRow("Edit title, notes and type", { pickedOpen = false; editing = true }, icon = AppIcons.Pencil)
                RowDivider()
                LinkRow("Share image", { pickedOpen = false; actions.onShare(a) }, icon = AppIcons.Share)
                RowDivider()
                LinkRow("Export GPX file", { pickedOpen = false; actions.onExportGpx(a) }, icon = AppIcons.Download)
                RowDivider()
                LinkRow("Delete activity", { pickedOpen = false; deleting = true }, icon = AppIcons.Trash, tint = Palette.Danger, titleColor = Palette.Danger)
            }
        }
        AppSheet(editing, { editing = false }, "Edit activity") { ActivityEditor(a) { title, notes, type -> editing = false; actions.onEdit(a, title, notes, type) } }
        ConfirmDialog(
            deleting, "Delete this activity?",
            "\"${a.title}\" from ${Formats.shortDay(a.date)} is removed from this phone, and records and achievements it earned are taken back. This cannot be undone.",
            "DELETE", { deleting = false; actions.onDelete(a) }, { deleting = false }, dismiss = "KEEP", danger = true, icon = AppIcons.Trash,
        )
    }
}

@Composable
private fun Nothing(state: HistoryState, inMonth: List<Activity>, actions: HistoryActions) {
    val latest = state.all.firstOrNull()
    when {
        state.filter.isActive -> EmptyState(AppIcons.Search, "Nothing found", "No activity matches. Try another word or fewer filters.", Modifier.card()) { GreyButton("CLEAR FILTERS", { actions.onFilter(HistoryFilter()) }, minHeight = 48.dp) }
        latest == null -> EmptyState(AppIcons.Runner, "No runs yet", "Every run you save is kept here with its route, splits and pace.", Modifier.card()) { BigButton("START RUN", actions.onStart, icon = AppIcons.Play, minHeight = 50.dp) }
        inMonth.isEmpty() -> EmptyState(AppIcons.Calendar, "No activities in ${Formats.month(state.month)}", "Your latest one was on ${Formats.day(latest.date, state.today)}.", Modifier.card()) { GreyButton("GO TO ${Formats.month(YearMonth.from(latest.date)).uppercase()}", { actions.onMonth(YearMonth.from(latest.date)) }, minHeight = 48.dp) }
    }
}

@Composable
private fun MonthBar(month: YearMonth, today: LocalDate, open: Boolean, onToggle: () -> Unit, onMonth: (YearMonth) -> Unit) {
    val turn by animateFloatAsState(if (open) 180f else 0f)
    val next = month.plusMonths(1)
    val hasNext = next <= YearMonth.from(today)
    Row(Modifier.fillMaxWidth().height(50.dp).card(Shape.Button), verticalAlignment = Alignment.CenterVertically) {
        BarIcon(AppIcons.ChevronLeft, "Previous month", { onMonth(month.minusMonths(1)) })
        Row(
            Modifier.weight(1f).height(50.dp).clip(Shape.Small).clickable(role = Role.Button, onClickLabel = if (open) "Hide the calendar" else "Show the calendar", onClick = onToggle),
            horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(AppIcons.Calendar, null, Modifier.size(21.dp))
            Text(Formats.month(month), Modifier.padding(start = 10.dp, end = 7.dp), style = AppType.rowTitle)
            Icon(AppIcons.ChevronDown, null, Modifier.size(18.dp).rotate(turn))
        }
        BarIcon(AppIcons.ChevronRight, "Next month", { onMonth(next) }, enabled = hasNext)
    }
}

@Composable
private fun MonthCalendar(month: YearMonth, today: LocalDate, activities: List<Activity>, selected: LocalDate?, unit: UnitSystem, modifier: Modifier, onDay: (LocalDate) -> Unit) {
    val byDay = remember(activities) { activities.groupBy { it.date }.mapValues { (_, a) -> a.sumOf { it.distanceM } } }
    val lead = month.atDay(1).dayOfWeek.value - 1
    val cells = (List(lead) { null } + (1..month.lengthOfMonth()).map { month.atDay(it) })
    Column(modifier.fillMaxWidth().card().padding(horizontal = 10.dp, vertical = 12.dp)) {
        Row {
            listOf("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN").forEach { Text(it, Modifier.weight(1f).clearAndSetSemantics {}, style = AppType.tiny.copy(fontSize = 10.sp), color = Palette.TextSecondary, textAlign = TextAlign.Center) }
        }
        cells.chunked(7).forEach { week ->
            Row(Modifier.padding(top = 2.dp)) {
                repeat(7) { i ->
                    val date = week.getOrNull(i)
                    Box(Modifier.weight(1f).height(46.dp), contentAlignment = Alignment.Center) {
                        if (date != null) {
                            val meters = byDay[date]
                            val isOn = date == selected
                            Box(
                                Modifier
                                    .size(40.dp)
                                    .clip(CircleShape)
                                    .background(if (meters != null) Palette.Lime.copy(alpha = if (selected == null || isOn) 1f else 0.45f) else Color.Transparent)
                                    .then(if (date == today && meters == null) Modifier.border(1.5.dp, Palette.Lime, CircleShape) else Modifier)
                                    .then(if (isOn) Modifier.border(2.dp, Palette.Text, CircleShape) else Modifier)
                                    .then(if (meters != null) Modifier.clickable(role = Role.Button) { onDay(date) } else Modifier)
                                    .semantics(mergeDescendants = true) { if (meters != null) stateDescription = "${Formats.distance(meters, unit)} ${unit.spokenPlural}" },
                                contentAlignment = Alignment.Center,
                            ) {
                                Text(
                                    date.dayOfMonth.toString(), style = AppType.rowTitle.copy(fontSize = 16.sp, fontWeight = if (meters != null) FontWeight.Bold else FontWeight.Medium),
                                    color = if (meters != null) Palette.OnLime else if (date > today) Palette.TextDisabled else Palette.Text,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun MonthCards(summary: PeriodSummary, activities: List<Activity>, unit: UnitSystem) {
    val onlyRuns = activities.all { it.type == ActivityType.RUN }
    Row(Modifier.fillMaxWidth().padding(vertical = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        MonthCard(AppIcons.Runner, summary.count.toString(), null, if (onlyRuns) (if (summary.count == 1) "RUN" else "RUNS") else "ACTIVITIES", Modifier.weight(1f))
        MonthCard(AppIcons.Road, Formats.distance(summary.distanceM, unit), unit.distanceLabel, "DISTANCE", Modifier.weight(1f))
        MonthCard(AppIcons.Stopwatch, Formats.pace(PeriodSummary.of(activities.filter { it.type.isOnFoot }.map { it.record }).paceSecPerKm, unit), unit.paceLabel, "AVG PACE", Modifier.weight(1f))
    }
}

@Composable
private fun MonthCard(icon: ImageVector, value: String, unit: String?, label: String, modifier: Modifier) {
    Column(
        modifier.card().padding(horizontal = 6.dp, vertical = 9.dp).semantics(mergeDescendants = true) {},
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Icon(icon, null, Modifier.size(21.dp))
        Measurement(value, unit, 24.sp, unitSize = 16.sp)
        Text(label, style = AppType.label.copy(fontSize = 13.5.sp, letterSpacing = 0.sp), color = Palette.TextSecondary, maxLines = 1)
    }
}

@Composable
private fun FoundBar(found: List<Activity>, filter: HistoryFilter, unit: UnitSystem, onFilter: (HistoryFilter) -> Unit) {
    Column(Modifier.fillMaxWidth().padding(bottom = 12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                "${found.size} ${if (found.size == 1) "activity" else "activities"}, ${Formats.distance(found.sumOf { it.distanceM }, unit)} ${unit.distanceLabel}",
                Modifier.weight(1f).padding(start = 4.dp), style = AppType.rowTitle,
            )
            TextAction("CLEAR", { onFilter(HistoryFilter()) }, style = AppType.caps.copy(fontSize = 13.sp))
        }
        val chips = buildList {
            filter.type?.let { add(it.label to filter.copy(type = null)) }
            if (filter.atLeast > 0) add("${filter.atLeast} ${unit.distanceLabel} or more" to filter.copy(atLeast = 0))
            if (filter.sort != HistorySort.NEWEST) add("${filter.sort.label} first" to filter.copy(sort = HistorySort.NEWEST))
        }
        if (chips.isNotEmpty()) {
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                chips.forEach { (label, without) -> Chip(label, true, { onFilter(without) }, icon = AppIcons.Close) }
            }
        }
    }
}

@Composable
private fun FilterPanel(filter: HistoryFilter, unit: UnitSystem, onChange: (HistoryFilter) -> Unit, onDone: () -> Unit) {
    @Composable
    fun <T> Choices(title: String, options: List<T>, selected: T, label: (T) -> String, pick: (T) -> Unit) {
        Text(title, Modifier.padding(top = 14.dp, bottom = 10.dp), style = AppType.rowTitle)
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) { options.forEach { Chip(label(it), it == selected, { pick(it) }) } }
    }
    Choices("Activity", listOf(null) + ActivityType.entries, filter.type, { it?.label ?: "All" }) { onChange(filter.copy(type = it)) }
    Choices("Distance", listOf(0, 3, 5, 10, 20), filter.atLeast, { if (it == 0) "Any" else "$it ${unit.distanceLabel} or more" }) { onChange(filter.copy(atLeast = it)) }
    Choices("Show first", HistorySort.entries, filter.sort, { it.label }) { onChange(filter.copy(sort = it)) }
    BigButton("SHOW RESULTS", onDone, Modifier.padding(top = 24.dp).fillMaxWidth())
}

/** How the row shares its width; the reference is drawn at phone width. */
private enum class Columns(val thumb: Int, val distance: Int, val time: Int, val pace: Int, val gap: Int) {
    TIGHT(46, 0, 0, 64, 9), PHONE(55, 44, 38, 48, 10), WIDE(76, 84, 80, 92, 16)
}

@Composable
private fun ActivityRow(a: Activity, state: HistoryState, map: ImageBitmap?, columns: Columns, first: Boolean, last: Boolean, onClick: () -> Unit, onMenu: () -> Unit) {
    val unit = state.unit
    val shape = RoundedCornerShape(topStart = if (first) 14.dp else 0.dp, topEnd = if (first) 14.dp else 0.dp, bottomStart = if (last) 14.dp else 0.dp, bottomEnd = if (last) 14.dp else 0.dp)
    val number = AppType.rowBody.copy(fontSize = 15.5.sp, letterSpacing = 0.sp, fontWeight = FontWeight.SemiBold)
    Box(Modifier.fillMaxWidth().clip(shape).background(Color(0xFF121212)).semantics { onClick("Open activity") { onClick(); true } }) {
        Row(Modifier.fillMaxWidth().clickable(role = Role.Button, onClick = onClick).heightIn(min = 62.dp).padding(start = 5.dp, top = 6.dp, bottom = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            RouteThumbnail(a.route, map, Modifier.width(columns.thumb.dp).aspectRatio(1.4f), stroke = 2.dp, shape = RoundedCornerShape(8.dp))
            Column(Modifier.weight(1f).padding(start = columns.gap.dp, end = 4.dp)) {
                Text(Formats.day(a.date, state.today), style = AppType.rowTitle.copy(fontSize = 16.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.sp), maxLines = 1, overflow = TextOverflow.Ellipsis)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    if (a.type != ActivityType.RUN) Icon(a.type.icon, a.type.label, Modifier.padding(end = 4.dp).size(14.dp), tint = Palette.TextSecondary)
                    Text(a.title, style = AppType.rowBody.copy(fontSize = 15.sp, letterSpacing = 0.sp), color = Color(0xFFC8C8C8), maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            }
            val distance = "${Formats.distance(a.distanceM, unit)} ${unit.distanceLabel}"
            val time = Formats.duration(a.movingMs)
            val pace = if (a.type.isOnFoot) "${Formats.pace(a.pace, unit)} ${unit.paceLabel}" else "${Formats.speed(a.averageSpeedMps, unit)} ${unit.speedLabel}"
            if (columns == Columns.TIGHT) {
                Column(Modifier.width(columns.pace.dp), horizontalAlignment = Alignment.End) {
                    Text(distance, Modifier.shrinkToFit(), style = number, maxLines = 1, softWrap = false)
                    Text(time, Modifier.shrinkToFit(), style = number, color = Palette.TextSecondary, maxLines = 1, softWrap = false)
                }
            } else {
                listOf(distance to columns.distance, time to columns.time, pace to columns.pace).forEach { (text, width) ->
                    Box(Modifier.padding(start = 3.dp).width(width.dp), contentAlignment = Alignment.Center) { Text(text, Modifier.shrinkToFit(), style = number, maxLines = 1, softWrap = false) }
                }
            }
            Box(Modifier.size(width = 32.dp, height = 50.dp).clip(Shape.Small).clickable(role = Role.Button, onClick = onMenu).semantics { contentDescription = "Options for ${a.title}" }, contentAlignment = Alignment.Center) {
                Icon(AppIcons.More, null, Modifier.size(19.dp))
            }
        }
        if (!last) HorizontalRule(Modifier.align(Alignment.BottomCenter).padding(horizontal = 6.dp))
    }
}
