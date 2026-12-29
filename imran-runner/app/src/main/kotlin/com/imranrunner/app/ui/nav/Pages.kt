package com.imranrunner.app.ui.nav

import android.net.Uri
import androidx.activity.compose.LocalActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.vector.rememberVectorPainter
import androidx.compose.ui.platform.LocalFontFamilyResolver
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.imranrunner.app.data.ActivityRepository
import com.imranrunner.app.data.BackupException
import com.imranrunner.app.data.Rewards
import com.imranrunner.app.di.AppContainer
import com.imranrunner.app.map.RoutePicture
import com.imranrunner.app.map.RunMap
import com.imranrunner.app.map.RunMapState
import com.imranrunner.app.model.Activity
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.MapLayers
import com.imranrunner.app.notify.Notifications
import com.imranrunner.app.share.Sharing
import com.imranrunner.app.tracking.LiveRoute
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.BottomNav
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.CircleButton
import com.imranrunner.app.ui.components.LinkRow
import com.imranrunner.app.ui.components.LocalOverlay
import com.imranrunner.app.ui.components.RouteShape
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.Tab
import com.imranrunner.app.ui.components.TitleBar
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.icons.Wordmark
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.screens.ActivityActions
import com.imranrunner.app.ui.screens.ActivityDetails
import com.imranrunner.app.ui.screens.ActivityScreen
import com.imranrunner.app.ui.screens.ActivityState
import com.imranrunner.app.ui.screens.HistoryActions
import com.imranrunner.app.ui.screens.HistoryFilter
import com.imranrunner.app.ui.screens.HistoryScreen
import com.imranrunner.app.ui.screens.HistoryState
import com.imranrunner.app.ui.screens.HomeScreen
import com.imranrunner.app.ui.screens.HomeState
import com.imranrunner.app.ui.screens.InProgress
import com.imranrunner.app.ui.screens.IncludedSheet
import com.imranrunner.app.ui.screens.LayersPicker
import com.imranrunner.app.ui.screens.ShareActions
import com.imranrunner.app.ui.screens.ShareCard
import com.imranrunner.app.ui.screens.ShareContent
import com.imranrunner.app.ui.screens.ShareLook
import com.imranrunner.app.ui.screens.ShareScreen
import com.imranrunner.app.ui.screens.ShareState
import com.imranrunner.app.ui.screens.StatsScreen
import com.imranrunner.core.analysis.HeartRateZone
import com.imranrunner.core.analysis.RunAnalysis
import com.imranrunner.core.analysis.Statistics
import com.imranrunner.core.export.Gpx
import com.imranrunner.core.export.RoutePrivacy
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.TrackPoint
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.Phase
import java.time.LocalDate
import java.time.YearMonth
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Changes at midnight, so a page left open does not keep yesterday's date. */
internal fun today(): Flow<LocalDate> = flow {
    while (true) {
        emit(LocalDate.now())
        delay(30_000)
    }
}.distinctUntilChanged()

private val WhileVisible = SharingStarted.WhileSubscribed(5_000)

@Composable
internal fun WithTabs(tab: Tab, nav: Navigator, content: @Composable () -> Unit) = Column(Modifier.fillMaxSize()) {
    Box(Modifier.weight(1f)) { content() }
    BottomNav(tab, { nav.tab(it) })
}

/** The map picture of one activity, as soon as there is one. */
@Composable
internal fun thumbnail(app: AppContainer, a: Activity): ImageBitmap? =
    produceState(app.pictures.ready(a), a.id, a.route) { if (value == null) value = app.pictures.thumbnail(a) }.value

// region Home

class HomeViewModel(app: AppContainer) : ViewModel() {
    val state: StateFlow<HomeState?> = combine(app.settings.user.filterNotNull(), app.activities.all, app.tracking.stats, today()) { user, all, live, day ->
        HomeState(
            name = user.profile.name,
            unit = user.settings.unit,
            week = Statistics.week(all.map { it.record }, day),
            weeklyGoalM = user.settings.weeklyGoalM,
            latest = all.firstOrNull(),
            inProgress = live?.let { InProgress(it.activity, it.distanceM, it.movingMs, it.phase == Phase.PAUSED) },
            today = day,
        )
    }.stateIn(viewModelScope, WhileVisible, null)
}

@Composable
fun HomeRoute(app: AppContainer, nav: Navigator) {
    val state by viewModel { HomeViewModel(app) }.state.collectAsStateWithLifecycle()
    var premium by remember { mutableStateOf(false) }
    val s = state ?: HomeState("", loading = true)
    val picture = s.latest?.let { thumbnail(app, it) }
    WithTabs(Tab.HOME, nav) {
        HomeScreen(s.copy(latestMap = picture), { nav.run() }, { nav.run() }, { nav.tab(Tab.HISTORY) }, { nav.activity(it.id) }, { nav.settings("GOALS") }, { premium = true })
    }
    IncludedSheet(premium) { premium = false }
}

// endregion

// region History

class HistoryViewModel(private val app: AppContainer) : ViewModel() {
    private val month = MutableStateFlow(YearMonth.now())
    private val filter = MutableStateFlow(HistoryFilter())
    val state: StateFlow<HistoryState?> = combine(app.settings.settings, app.activities.all, month, filter, today()) { s, all, m, f, day -> HistoryState(m, day, s.unit, all, f) }.stateIn(viewModelScope, WhileVisible, null)

    fun setMonth(m: YearMonth) { month.value = m }
    fun setFilter(f: HistoryFilter) { filter.value = f }
    fun edit(a: Activity, title: String, notes: String, type: ActivityType) { viewModelScope.launch { app.activities.edit(a.id, title, notes, type) } }
    fun delete(a: Activity) { viewModelScope.launch { app.activities.delete(a.id) } }
}

@Composable
fun HistoryRoute(app: AppContainer, nav: Navigator) {
    val vm = viewModel { HistoryViewModel(app) }
    val state by vm.state.collectAsStateWithLifecycle()
    var premium by remember { mutableStateOf(false) }
    val gpx = rememberGpxExport(app)
    val everything = rememberDataExport(app)
    WithTabs(Tab.HISTORY, nav) {
        HistoryScreen(
            state ?: HistoryState(YearMonth.now(), loading = true),
            HistoryActions(
                onMonth = { vm.setMonth(it) }, onFilter = { vm.setFilter(it) }, onStatistics = { nav.stats() }, onOpen = { nav.activity(it.id) },
                onEdit = { a, title, notes, type -> vm.edit(a, title, notes, type) }, onShare = { nav.share(it.id) }, onExportGpx = { gpx(it) }, onDelete = { vm.delete(it) },
                onExportAll = { everything() }, onStart = { nav.run() }, onPremium = { premium = true },
            ),
        ) { thumbnail(app, it) }
    }
    IncludedSheet(premium) { premium = false }
}

@Composable
fun StatsRoute(app: AppContainer, nav: Navigator) {
    val records by remember { app.activities.all.map { list -> list.map { it.record } } }.collectAsStateWithLifecycle(emptyList())
    val settings by app.settings.settings.collectAsStateWithLifecycle(AppSettings())
    val day by remember { today() }.collectAsStateWithLifecycle(LocalDate.now())
    StatsScreen(records, settings.unit, day) { nav.back() }
}

// endregion

// region One activity

class ActivityViewModel(private val app: AppContainer, private val id: Long) : ViewModel() {
    val settings: StateFlow<AppSettings> = app.settings.settings.stateIn(viewModelScope, SharingStarted.Eagerly, app.settings.user.value?.settings ?: AppSettings())
    val activity: StateFlow<Activity?> = app.activities.everything.filterNotNull().map { list -> list.firstOrNull { it.id == id } }.stateIn(viewModelScope, SharingStarted.Eagerly, app.activities.everything.value?.firstOrNull { it.id == id })
    private val _points = MutableStateFlow<List<TrackPoint>?>(null)
    val points: StateFlow<List<TrackPoint>?> = _points.asStateFlow()
    val details: StateFlow<ActivityDetails?> = combine(_points.filterNotNull(), app.settings.user.filterNotNull()) { points, user ->
        val zones = HeartRateZone.distribution(points, user.profile.body(LocalDate.now().year).maxHeartRate)
        ActivityDetails(
            RunAnalysis.splits(points, user.settings.unit),
            RunAnalysis.series(points),
            if (zones.values.sum() > 0) HeartRateZone.entries.map { it to (zones[it] ?: 0L) } else emptyList(),
        )
    }.stateIn(viewModelScope, WhileVisible, null)
    val rewards: StateFlow<Rewards> = combine(activity.filterNotNull(), app.activities.all) { a, all -> app.activities.rewards(a, all) }.stateIn(viewModelScope, WhileVisible, Rewards())
    private val _busy = MutableStateFlow(false)
    val busy: StateFlow<Boolean> = _busy.asStateFlow()

    init {
        viewModelScope.launch {
            _points.value = app.activities.points(id)
            addWatchHeartRate()
        }
    }

    /** A watch may deliver its heart rate minutes after the run, so this is tried for two days. */
    private suspend fun addWatchHeartRate() {
        val a = activity.filterNotNull().first()
        if (a.averageHeartRate != null || System.currentTimeMillis() - a.endedAtMs > 2 * 86_400_000L) return
        val beats = app.health.heartRate(a)
        if (beats.isEmpty()) return
        app.activities.addHeartRate(id, beats)
        _points.value = app.activities.points(id)
    }

    fun save(onSaved: (Rewards) -> Unit) {
        if (_busy.value) return
        _busy.value = true
        viewModelScope.launch {
            val rewards = app.activities.save(id)
            _busy.value = false
            onSaved(rewards)
            app.scope.launch { afterSave(app, id, rewards) }
        }
    }

    fun edit(title: String, notes: String, type: ActivityType) { viewModelScope.launch { app.activities.edit(id, title, notes, type) } }

    fun delete(onDone: () -> Unit) {
        viewModelScope.launch {
            onDone()
            app.scope.launch { app.activities.delete(id) }
        }
    }
}

/** Everything that follows from a saved activity but nobody should have to wait for. */
private suspend fun afterSave(app: AppContainer, id: Long, rewards: Rewards) {
    val s = app.settings.current().settings
    val a = app.activities.get(id) ?: return
    if (s.syncHealthConnect) app.health.write(a, app.activities.points(id))
    val context = app.context
    if (s.notifications.achievements) Notifications.achievements(context, rewards.achievements)
    if (s.notifications.goalProgress) {
        val all = app.activities.current()
        val records = all.map { it.record }
        val before = records.filter { it.id != id }
        val week = Statistics.week(records, a.date).summary.distanceM
        val month = Statistics.month(records, YearMonth.from(a.date)).summary.distanceM
        fun crossed(goal: Double, now: Double, earlier: Double) = goal > 0 && now >= goal && earlier < goal
        when {
            crossed(s.monthlyGoalM, month, Statistics.month(before, YearMonth.from(a.date)).summary.distanceM) -> Notifications.goalReached(context, "Monthly", month, s.unit)
            crossed(s.weeklyGoalM, week, Statistics.week(before, a.date).summary.distanceM) -> Notifications.goalReached(context, "Weekly", week, s.unit)
        }
    }
}

@Composable
fun ActivityRoute(app: AppContainer, id: Long, nav: Navigator, onEarned: (Rewards) -> Unit) {
    val vm = viewModel(key = "activity-$id") { ActivityViewModel(app, id) }
    val activity by vm.activity.collectAsStateWithLifecycle()
    val details by vm.details.collectAsStateWithLifecycle()
    val rewards by vm.rewards.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val busy by vm.busy.collectAsStateWithLifecycle()
    val overlay = LocalOverlay.current
    val gpx = rememberGpxExport(app)
    var premium by remember { mutableStateOf(false) }
    val a = activity ?: return
    ActivityScreen(
        ActivityState(a, details, settings.unit, rewards.records, rewards.achievements, busy),
        ActivityActions(
            onBack = { nav.back() },
            onSave = { vm.save { earned -> overlay.show("${a.type.noun.replaceFirstChar { it.uppercase() }} saved"); onEarned(earned) } },
            onEdit = { title, notes, type -> vm.edit(title, notes, type) },
            onDelete = { vm.delete { nav.back() } },
            onShare = { nav.share(id) },
            onExportGpx = { gpx(a) },
            onMap = { if (!a.route.isEmpty) nav.map(id) else overlay.show("No route was recorded for this activity") },
            onPremium = { premium = true },
        ),
    ) { RoutePicture(a.route, app.pictures, MapLayers(settings.layers.style, settings.layers.labels), it) }
    IncludedSheet(premium) { premium = false }
}

/** The recorded route on a map that can be moved and zoomed. */
@Composable
fun MapRoute(app: AppContainer, id: Long, nav: Navigator) {
    val vm = viewModel(key = "activity-$id") { ActivityViewModel(app, id) }
    val activity by vm.activity.collectAsStateWithLifecycle()
    val points by vm.points.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val scope = rememberCoroutineScope()
    val map = remember { RunMapState(following = false) }
    var layers by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize().topInset()) {
        TitleBar(activity?.title?.uppercase() ?: "ROUTE", { nav.back() })
        Box(Modifier.weight(1f)) {
            RunMap(map, settings.layers, Modifier.fillMaxSize(), remember(points) { LiveRoute.of(points.orEmpty()) }, finished = true)
            Column(Modifier.align(Alignment.BottomEnd).padding(14.dp).bottomInset()) {
                CircleButton(AppIcons.Recenter, "Show the whole route", { map.showAll() }, size = 48.dp)
                CircleButton(AppIcons.Layers, "Map layers", { layers = true }, Modifier.padding(top = 9.dp), size = 48.dp)
            }
        }
    }
    AppSheet(layers, { layers = false }, "Map layers") { LayersPicker(settings.layers) { l -> scope.launch { app.settings.updateSettings { it.copy(layers = l) } } } }
}

// endregion

// region Sharing

@Composable
fun ShareRoute(app: AppContainer, id: Long, nav: Navigator) {
    val vm = viewModel(key = "activity-$id") { ActivityViewModel(app, id) }
    val activity by vm.activity.collectAsStateWithLifecycle()
    val points by vm.points.collectAsStateWithLifecycle()
    val settings by vm.settings.collectAsStateWithLifecycle()
    val rewards by vm.rewards.collectAsStateWithLifecycle()
    val overlay = LocalOverlay.current
    val scope = rememberCoroutineScope()
    val fonts = LocalFontFamilyResolver.current
    val logo = rememberVectorPainter(Wordmark.image)
    val runner = rememberVectorPainter(AppIcons.Runner)
    var look by rememberSaveable { mutableStateOf(ShareLook.MAP) }
    var photoUri by rememberSaveable { mutableStateOf<Uri?>(null) }
    val photo by produceState<ImageBitmap?>(null, photoUri) { value = photoUri?.let { app.photos.read(it, ShareCard.WIDTH) }?.asImageBitmap() }
    val pick = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri -> if (uri != null) { photoUri = uri; look = ShareLook.PHOTO } }
    val a = activity
    val track = points
    if (a == null || track == null) return

    // What is hidden in the picture is really gone from it: the route is cut before anything is drawn.
    val shown = remember(a, track, settings.privacy) {
        if (!settings.privacy.hideEnds) a else a.copy(route = RouteShape.decode(ActivityRepository.preview(RoutePrivacy.trim(track, settings.privacy.hideRadiusM.toDouble()))))
    }
    var map by remember(shown, settings.privacy.mapInShares) { mutableStateOf<ImageBitmap?>(null) }
    LaunchedEffect(shown, settings.privacy.mapInShares) {
        val bounds = shown.route.bounds
        if (settings.privacy.mapInShares && bounds != null) map = app.pictures.picture(ShareCard.camera(bounds), MapLayers())
    }
    val highlight = rewards.achievements.firstOrNull()?.title
    val image = remember(shown, look, map, photo, highlight, settings.unit) { ShareCard.draw(ShareContent(shown, settings.unit, look, map, photo, highlight), fonts, logo, runner) }
    val save = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("image/png")) { uri ->
        if (uri != null) scope.launch { overlay.show(if (app.sharing.savePicture(image.asAndroidBitmap(), uri)) "Picture saved" else "The picture could not be saved") }
    }
    val instagram = remember { app.sharing.hasInstagram }
    ShareScreen(
        ShareState(look, image, !shown.route.isEmpty, photo != null, instagram, if (settings.privacy.hideEnds) "Start and finish are hidden" else null),
        ShareActions(
            onLook = { look = it },
            onPhoto = { pick.launch(androidx.activity.result.PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
            onShare = { scope.launch { app.sharing.share(app.sharing.storyFile(image.asAndroidBitmap(), a)) } },
            onInstagram = { scope.launch { if (!app.sharing.toInstagramStory(app.sharing.storyFile(image.asAndroidBitmap(), a))) overlay.show("Instagram could not be opened") } },
            onSave = {
                scope.launch {
                    if (android.os.Build.VERSION.SDK_INT < 29) save.launch(Gpx.fileName(a.title, a.startedAt, "png"))
                    else overlay.show(if (app.sharing.saveToGallery(image.asAndroidBitmap(), a)) "Saved to your gallery" else "The picture could not be saved")
                }
            },
            onBack = { nav.back() },
        ),
    )
}

/** Asks where a GPX file should go, then puts it there. */
@Composable
internal fun rememberGpxExport(app: AppContainer): (Activity) -> Unit {
    val scope = rememberCoroutineScope()
    val overlay = LocalOverlay.current
    var open by remember { mutableStateOf(false) }
    var chosen by rememberSaveable { mutableStateOf<Long?>(null) }
    suspend fun hidden() = app.settings.current().settings.privacy.let { if (it.hideEnds) it.hideRadiusM else null }
    val save = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument(Sharing.GPX)) { uri ->
        val id = chosen
        if (uri != null && id != null) scope.launch {
            val a = app.activities.get(id) ?: return@launch
            overlay.show(if (app.sharing.saveGpx(a, app.activities.points(id), null, uri)) "GPX file saved" else "The file could not be saved")
        }
    }
    AppSheet(open, { open = false }, "Export GPX") {
        CardGroup {
            LinkRow("Save to this phone", {
                open = false
                scope.launch { chosen?.let { app.activities.get(it) }?.let { save.launch(Gpx.fileName(it.title, it.startedAt)) } }
            }, body = "The complete route, for you", icon = AppIcons.Download)
            RowDivider()
            LinkRow("Send to another app", {
                open = false
                scope.launch { chosen?.let { app.activities.get(it) }?.let { app.sharing.shareGpx(it, app.activities.points(it.id), hidden()) } }
            }, body = "Strava, Garmin Connect, email and others", icon = AppIcons.Share)
        }
    }
    return { a ->
        chosen = a.id
        if (a.route.isEmpty) overlay.show("No route was recorded for this activity") else open = true
    }
}

/** "Export my data": asks for a place, then writes everything there. */
@Composable
internal fun rememberDataExport(app: AppContainer, onWorking: (Boolean) -> Unit = {}): () -> Unit {
    val scope = rememberCoroutineScope()
    val overlay = LocalOverlay.current
    val save = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri ->
        if (uri != null) scope.launch {
            onWorking(true)
            try {
                val n = app.backup.export(uri)
                overlay.show("Exported $n ${if (n == 1) "activity" else "activities"}")
            } catch (e: CancellationException) {
                throw e
            } catch (e: BackupException) {
                overlay.show(e.message ?: "The export did not work", isError = true)
            } catch (_: java.io.IOException) {
                overlay.show("The export did not work. Is there enough space?", isError = true)
            } finally {
                onWorking(false)
            }
        }
    }
    return { save.launch("imran-runner-data-${LocalDate.now()}.zip") }
}

// endregion
