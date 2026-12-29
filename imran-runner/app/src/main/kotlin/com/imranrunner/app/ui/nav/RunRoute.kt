package com.imranrunner.app.ui.nav

import android.content.Intent
import android.provider.Settings
import android.view.WindowManager
import androidx.activity.compose.LocalActivity
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.movableContentOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.LifecycleStartEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import com.imranrunner.app.di.AppContainer
import com.imranrunner.app.map.RunMap
import com.imranrunner.app.map.RunMapState
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.GpsProblem
import com.imranrunner.app.model.PermissionKind
import com.imranrunner.app.tracking.TrackingService
import com.imranrunner.app.ui.components.BottomNav
import com.imranrunner.app.ui.components.ConfirmDialog
import com.imranrunner.app.ui.components.LocalOverlay
import com.imranrunner.app.ui.components.Tab
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.screens.CountdownScreen
import com.imranrunner.app.ui.screens.IncludedSheet
import com.imranrunner.app.ui.screens.LiveActions
import com.imranrunner.app.ui.screens.LiveScreen
import com.imranrunner.app.ui.screens.LiveState
import com.imranrunner.app.ui.screens.MusicActions
import com.imranrunner.app.ui.screens.PausedActions
import com.imranrunner.app.ui.screens.PausedScreen
import com.imranrunner.app.ui.screens.PausedState
import com.imranrunner.app.ui.screens.PrepActions
import com.imranrunner.app.ui.screens.PrepScreen
import com.imranrunner.app.ui.screens.PrepState
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.Lap
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.tracking.LiveStats
import com.imranrunner.core.tracking.Phase
import com.imranrunner.core.voice.CoachPhrases
import com.imranrunner.core.voice.CoachSettings
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

/** What the runner has chosen for the next activity, and the countdown to it. */
class RunViewModel(private val app: AppContainer) : ViewModel() {
    data class Plan(val type: ActivityType = ActivityType.RUN, val goal: RunGoal = RunGoal.Open)

    private val _plan = MutableStateFlow(Plan())
    val plan: StateFlow<Plan> = _plan.asStateFlow()
    private val _countdown = MutableStateFlow<Int?>(null)
    /** Seconds left, or null when no countdown is running. */
    val countdown: StateFlow<Int?> = _countdown.asStateFlow()
    private val _finishing = MutableStateFlow(false)
    val finishing: StateFlow<Boolean> = _finishing.asStateFlow()
    private val _locked = MutableStateFlow(false)
    val locked: StateFlow<Boolean> = _locked.asStateFlow()

    val settings: StateFlow<AppSettings> = app.settings.settings.stateIn(viewModelScope, SharingStarted.Eagerly, app.settings.user.value?.settings ?: AppSettings())
    val pastRoutes = app.activities.all.map { list -> list.filter { !it.route.isEmpty }.take(200).map { it.route } }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    private var counting: Job? = null

    fun setType(type: ActivityType) { _plan.value = _plan.value.copy(type = type) }
    fun setGoal(goal: RunGoal) { _plan.value = _plan.value.copy(goal = goal) }
    fun setLocked(on: Boolean) { _locked.value = on }
    fun change(edit: (AppSettings) -> AppSettings) { viewModelScope.launch { app.settings.updateSettings(edit) } }

    fun sample(coach: CoachSettings) = app.coach.say(sampleWords(CoachPhrases(coach, settings.value.unit), _plan.value.type), coach.speechRate)

    /** Counts down, then starts. [onStarted] runs while the app is certainly on screen. */
    fun start(onStarted: () -> Unit, onFailed: () -> Unit) {
        if (counting?.isActive == true || app.tracking.isRecording) return
        _locked.value = false
        counting = viewModelScope.launch {
            for (left in settings.value.countdownSeconds downTo 1) {
                _countdown.value = left
                if (settings.value.vibrateButtons) app.haptics.tick()
                delay(1_000)
            }
            begin(onStarted, onFailed)
        }
    }

    fun skip(onStarted: () -> Unit, onFailed: () -> Unit) {
        if (_countdown.value == null || _countdown.value == 0) return
        counting?.cancel()
        counting = viewModelScope.launch { begin(onStarted, onFailed) }
    }

    fun cancel() {
        if (_countdown.value == 0) return
        counting?.cancel()
        _countdown.value = null
    }

    private suspend fun begin(onStarted: () -> Unit, onFailed: () -> Unit) {
        _countdown.value = 0
        val started = app.tracking.start(_plan.value.type, _plan.value.goal)
        if (started) onStarted() else onFailed()
        // "GO" stays just long enough to be seen; recording is already running behind it.
        delay(450)
        _countdown.value = null
        _plan.value = _plan.value.copy(goal = RunGoal.Open)
    }

    fun finish(onDone: (Long) -> Unit, onFailed: () -> Unit) {
        if (_finishing.value) return
        _finishing.value = true
        viewModelScope.launch {
            val done = app.tracking.finish()
            if (done != null) {
                onDone(done.id)
                // The paused page stays until the summary has covered it.
                delay(700)
            } else {
                onFailed()
            }
            _finishing.value = false
        }
    }

    fun discard(onDone: () -> Unit) {
        viewModelScope.launch {
            app.tracking.discard()
            onDone()
        }
    }
}

private enum class RunStage { PREP, COUNTDOWN, LIVE, PAUSED }

/** Preparing, counting down, running and paused share one page and one map, which never reloads. */
@Composable
fun RunRoute(app: AppContainer, vm: RunViewModel, nav: Navigator) {
    val activity = LocalActivity.current
    val overlay = LocalOverlay.current
    val settings by vm.settings.collectAsStateWithLifecycle()
    val plan by vm.plan.collectAsStateWithLifecycle()
    val countdown by vm.countdown.collectAsStateWithLifecycle()
    val finishing by vm.finishing.collectAsStateWithLifecycle()
    val locked by vm.locked.collectAsStateWithLifecycle()
    val live by app.tracking.stats.collectAsStateWithLifecycle()
    val gps by app.tracking.gps.collectAsStateWithLifecycle()
    val music by app.music.state.collectAsStateWithLifecycle()
    val storageProblem by app.tracking.storageProblem.collectAsStateWithLifecycle()
    val permissions = rememberPermissions(app)

    LifecycleStartEffect(Unit) {
        app.tracking.watch(true)
        app.music.watch(true)
        onStopOrDispose {
            // Android does not let an app in the background begin a recording.
            vm.cancel()
            app.tracking.watch(false)
            app.music.watch(false)
        }
    }

    // The last numbers stay visible while the finished activity is being stored.
    var last by remember { mutableStateOf<LiveStats?>(null) }
    if (live != null) last = live
    val stats = live ?: last?.takeIf { finishing }
    val stage = when {
        countdown != null -> RunStage.COUNTDOWN
        stats == null -> RunStage.PREP
        stats.phase == Phase.PAUSED || finishing -> RunStage.PAUSED
        else -> RunStage.LIVE
    }

    KeepScreenOn(settings.keepScreenOn && stage == RunStage.LIVE)

    val mapState = remember { RunMapState() }
    LaunchedEffect(stage) { if (stage == RunStage.PAUSED) mapState.showAll() else mapState.recenter() }
    val currentSettings by rememberUpdatedState(settings)
    val map = remember {
        movableContentOf { modifier: Modifier, credit: Alignment ->
            val route by app.tracking.route.collectAsStateWithLifecycle()
            val position by app.tracking.position.collectAsStateWithLifecycle()
            val past by vm.pastRoutes.collectAsStateWithLifecycle()
            RunMap(mapState, currentSettings.layers, modifier, route, position, past, credit = credit)
        }
    }

    val musicActions = remember {
        MusicActions(
            onPrevious = { app.music.previous() }, onPlayPause = { app.music.playPause() }, onNext = { app.music.next() },
            onOpen = { app.music.open(it) },
            onAllowTitles = { activity?.open(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) },
        )
    }
    var asking by remember { mutableStateOf(false) }
    fun started() {
        if (activity != null) TrackingService.start(activity)
    }
    fun failed() = overlay.show("Recording could not start. Is the phone's storage full?", isError = true)
    fun start() {
        when (gps.problem) {
            GpsProblem.PERMISSION, GpsProblem.APPROXIMATE_ONLY -> permissions.allow(PermissionKind.LOCATION)
            GpsProblem.LOCATION_OFF, GpsProblem.NO_RECEIVER -> nav.gpsHelp()
            null -> if (gps.isReady) vm.start({ started() }, { failed() }) else asking = true
        }
    }
    LaunchedEffect(storageProblem) { if (storageProblem) overlay.show("The phone's storage is full. Free some space so your run can be saved.", isError = true) }

    // One page at a time: two pages fading into each other would each need a map of their own.
    val appear = remember(stage) { Animatable(if (stage == RunStage.COUNTDOWN) 1f else 0f) }
    LaunchedEffect(stage) { appear.animateTo(1f, tween(220)) }
    Box(Modifier.fillMaxSize().graphicsLayer { alpha = appear.value }) {
        when (stage) {
            RunStage.PREP -> PrepScreen(
                PrepState(plan.type, plan.goal, settings.unit, gps, settings.coach, music, settings.layers, mapState.metersPerDp, mapState.following),
                PrepActions(
                    onBack = { nav.back() },
                    onSettings = { nav.settings("RECORDING") },
                    onStart = { start() },
                    onType = { vm.setType(it) },
                    onGoal = { vm.setGoal(it) },
                    onCoach = { c -> vm.change { it.copy(coach = c) } },
                    onCoachSample = { vm.sample(settings.coach) },
                    onLayers = { l -> vm.change { it.copy(layers = l) } },
                    onRecenter = { if (gps.problem == null) mapState.recenter() else nav.gpsHelp() },
                    onGps = { nav.gpsHelp() },
                    music = musicActions,
                ),
            ) { map(it, Alignment.BottomStart) }

            RunStage.COUNTDOWN -> {
                // Kept behind the numbers, so the run begins with a map that is already there.
                map(Modifier.fillMaxSize(), Alignment.BottomStart)
                CountdownScreen(countdown ?: 0, plan.type, { vm.skip({ started() }, { failed() }) }, { vm.cancel() })
            }

            RunStage.LIVE -> LiveScreen(
                LiveState(stats ?: LiveStats(), settings.unit, gps, mapState.following, music, rememberFreshLap(stats?.laps.orEmpty()), locked),
                LiveActions(
                    onPause = { app.tracking.pause() },
                    onLap = { app.tracking.lap() },
                    onLock = { vm.setLocked(it) },
                    onRecenter = { mapState.recenter() },
                    onGps = { nav.gpsHelp() },
                    music = musicActions,
                ),
            ) { map(it, Alignment.BottomCenter) }

            RunStage.PAUSED -> Column(Modifier.fillMaxSize()) {
                var premium by remember { mutableStateOf(false) }
                Box(Modifier.weight(1f)) {
                    PausedScreen(
                        PausedState(stats ?: LiveStats(phase = Phase.PAUSED), settings.unit, mapState.metersPerDp, mapState.following),
                        PausedActions(
                            onResume = { if (!finishing) app.tracking.resume() },
                            onFinish = { vm.finish({ nav.finished(it) }, { overlay.show("Your run could not be stored. Free some space and press FINISH again.", isError = true) }) },
                            onDiscard = { vm.discard { nav.home() } },
                            onRecenter = { if (mapState.following) mapState.showAll() else mapState.recenter() },
                            onSettings = { nav.settings("RECORDING") },
                            onGps = { nav.gpsHelp() },
                            onPremium = { premium = true },
                        ),
                    ) { map(it, Alignment.BottomStart) }
                }
                BottomNav(Tab.RUN, { nav.tab(it) })
                IncludedSheet(premium) { premium = false }
            }
        }
    }

    ConfirmDialog(
        asking, "Weak GPS signal", if (gps.accuracyM == null) "The phone has not found your position yet. The first part of your ${plan.type.noun} would be missing. Step outside and wait a few seconds for the best result." else
            "The first few hundred metres may be inaccurate. Waiting a few seconds under open sky helps.",
        "START ANYWAY", { asking = false; vm.start({ started() }, { failed() }) }, { asking = false }, dismiss = "WAIT", icon = AppIcons.Satellite,
    )
}

/** The lap that was just taken, for a few seconds. Laps from before the page opened are old news. */
@Composable
private fun rememberFreshLap(laps: List<Lap>): Lap? {
    var seen by remember { mutableStateOf(laps.size) }
    var fresh by remember { mutableStateOf<Lap?>(null) }
    LaunchedEffect(laps.size) {
        if (laps.size > seen) {
            seen = laps.size
            fresh = laps.last()
            delay(5_000)
            fresh = null
        }
    }
    return fresh
}

@Composable
private fun KeepScreenOn(on: Boolean) {
    val window = LocalActivity.current?.window ?: return
    DisposableEffect(on) {
        if (on) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        onDispose { window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) }
    }
}
