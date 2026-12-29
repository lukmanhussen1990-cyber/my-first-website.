package com.imranrunner.app.ui.nav

import android.annotation.SuppressLint
import android.app.Activity.RESULT_OK
import android.bluetooth.BluetoothAdapter
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.LocalActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.core.content.FileProvider
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.lifecycle.compose.LifecycleStartEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.imranrunner.app.BuildConfig
import com.imranrunner.app.data.BackupException
import com.imranrunner.app.di.AppContainer
import com.imranrunner.app.map.MapStyle
import com.imranrunner.app.model.Activity
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.PermissionKind
import com.imranrunner.app.model.PermissionState
import com.imranrunner.app.model.Profile
import com.imranrunner.app.ui.components.LocalOverlay
import com.imranrunner.app.ui.components.Tab
import com.imranrunner.app.ui.screens.AboutScreen
import com.imranrunner.app.ui.screens.AccuracyScreen
import com.imranrunner.app.ui.screens.AchievementsScreen
import com.imranrunner.app.ui.screens.BackupScreen
import com.imranrunner.app.ui.screens.BackupState
import com.imranrunner.app.ui.screens.CoachScreen
import com.imranrunner.app.ui.screens.EditProfileScreen
import com.imranrunner.app.ui.screens.GoalsScreen
import com.imranrunner.app.ui.screens.GpsChecks
import com.imranrunner.app.ui.screens.GpsHelpActions
import com.imranrunner.app.ui.screens.GpsHelpScreen
import com.imranrunner.app.ui.screens.HealthStatus
import com.imranrunner.app.ui.screens.IncludedSheet
import com.imranrunner.app.ui.screens.Licence
import com.imranrunner.app.ui.screens.NotificationsScreen
import com.imranrunner.app.ui.screens.OnboardingDraft
import com.imranrunner.app.ui.screens.OnboardingScreen
import com.imranrunner.app.ui.screens.PermissionsScreen
import com.imranrunner.app.ui.screens.PhotoActions
import com.imranrunner.app.ui.screens.PrivacyScreen
import com.imranrunner.app.ui.screens.ProfilePage
import com.imranrunner.app.ui.screens.ProfileScreen
import com.imranrunner.app.ui.screens.ProfileState
import com.imranrunner.app.ui.screens.RecordingScreen
import com.imranrunner.app.ui.screens.RecordsScreen
import com.imranrunner.app.ui.screens.SensorsActions
import com.imranrunner.app.ui.screens.SensorsScreen
import com.imranrunner.app.ui.screens.SensorsState
import com.imranrunner.app.ui.screens.UnitsScreen
import com.imranrunner.app.ui.screens.suggestedWeeklyGoal
import com.imranrunner.core.analysis.AchievementEvaluator
import com.imranrunner.core.analysis.PeriodSummary
import com.imranrunner.core.analysis.PersonalBests
import com.imranrunner.core.analysis.Statistics
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.LiveStats
import com.imranrunner.core.voice.CoachPhrases
import java.io.File
import java.io.IOException
import java.time.Instant
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.YearMonth
import java.time.ZoneId
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlin.math.roundToInt

private fun Long.toLocalDate(): LocalDate = Instant.ofEpochMilli(this).atZone(ZoneId.systemDefault()).toLocalDate()

/** Everything the profile and its pages show, worked out from the saved activities. */
class ProfileViewModel(private val app: AppContainer) : ViewModel() {
    data class Data(
        val profile: Profile = Profile(), val settings: AppSettings = AppSettings(), val activities: List<Activity> = emptyList(), val today: LocalDate = LocalDate.now(),
    ) {
        val records = activities.map { it.record }
        val since: LocalDate = listOfNotNull(profile.joinedAtMs.takeIf { it > 0 }?.toLocalDate(), activities.minOfOrNull { it.date }).minOrNull() ?: today
        val lifetime = PeriodSummary.of(records)
        val week = Statistics.week(records, today).summary
        val month = Statistics.month(records, YearMonth.from(today)).summary
        val bests = PersonalBests.of(records)
        val achievements = AchievementEvaluator.evaluate(records)
    }

    val data: StateFlow<Data?> = combine(app.settings.user.filterNotNull(), app.activities.all, today()) { user, all, day -> Data(user.profile, user.settings, all, day) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    fun change(edit: (AppSettings) -> AppSettings) { viewModelScope.launch { app.settings.updateSettings(edit) } }

    fun save(next: Profile) { viewModelScope.launch { app.settings.updateProfile { next.copy(photo = it.photo, joinedAtMs = it.joinedAtMs) } } }

    fun setPhoto(uri: Uri?, onFailed: () -> Unit) {
        viewModelScope.launch {
            val name = if (uri == null) null else app.photos.save(uri) ?: return@launch onFailed()
            app.settings.updateProfile { it.copy(photo = name) }
            app.photos.deleteExcept(name)
        }
    }

    fun coachSample(unit: UnitSystem, settings: AppSettings) {
        val words = CoachPhrases(settings.coach, unit)
        app.coach.say(sampleWords(words, ActivityType.RUN), settings.coach.speechRate)
    }
}

/** An example announcement. It is only spoken, never stored. */
internal fun sampleWords(words: CoachPhrases, type: ActivityType): String =
    words.progress(LiveStats(activity = type, distanceM = 2_000.0, movingMs = 660_000, averagePaceSecPerKm = 330.0, averageSpeedMps = 3.03, calories = 145.0)).ifEmpty { "The voice coach is ready." }

@Composable
private fun profilePhoto(app: AppContainer, name: String?): ImageBitmap? = produceState<ImageBitmap?>(null, name) { value = app.photos.load(name)?.asImageBitmap() }.value

@Composable
fun ProfileRoute(app: AppContainer, nav: Navigator) {
    val vm = viewModel { ProfileViewModel(app) }
    val data by vm.data.collectAsStateWithLifecycle()
    val permissions = rememberPermissions(app)
    var premium by remember { mutableStateOf(false) }
    val d = data ?: ProfileViewModel.Data()
    val open = permissions.items.filter { !it.isFine }
    val state = ProfileState(
        profile = d.profile, photo = profilePhoto(app, d.profile.photo), settings = d.settings, since = d.since, lifetime = d.lifetime, month = d.month, bests = d.bests, achievements = d.achievements,
        permissions = when {
            permissions.items.isEmpty() -> ""
            open.isEmpty() -> "Everything is allowed"
            open.size == 1 -> "${open[0].kind.title} is not allowed"
            else -> "${open.size} are not allowed"
        },
        sensors = d.settings.heartSensor?.name.orEmpty(),
        backup = if (d.settings.lastBackupMs > 0) "Last backup ${Formats.day(d.settings.lastBackupMs.toLocalDate(), d.today)}" else "",
    )
    WithTabs(Tab.PROFILE, nav) { ProfileScreen(state, { nav.settings(it.name) }, { on -> vm.change { it.copy(coach = it.coach.copy(enabled = on)) } }, { premium = true }) }
    IncludedSheet(premium) { premium = false }
}

/** Every page behind the profile. */
@Composable
fun PageRoute(app: AppContainer, page: ProfilePage, nav: Navigator) {
    val vm = viewModel { ProfileViewModel(app) }
    val data by vm.data.collectAsStateWithLifecycle()
    val d = data ?: return
    val s = d.settings
    val activity = LocalActivity.current
    val overlay = LocalOverlay.current
    val back = { nav.back() }
    var premium by remember { mutableStateOf(false) }
    fun dateOf(runId: Long?, atMs: Long): LocalDate = d.activities.firstOrNull { it.id == runId }?.date ?: atMs.toLocalDate()
    when (page) {
        ProfilePage.EDIT -> EditProfileScreen(d.profile, profilePhoto(app, d.profile.photo), s.unit, d.today.year, rememberPhotoActions(app, vm), { vm.save(it); nav.back() }, back)
        ProfilePage.GOALS -> GoalsScreen(s.weeklyGoalM, s.monthlyGoalM, d.week.distanceM, d.month.distanceM, s.unit, { m -> vm.change { it.copy(weeklyGoalM = m) } }, { m -> vm.change { it.copy(monthlyGoalM = m) } }, back)
        ProfilePage.RECORDS -> RecordsScreen(d.bests, s.unit, d.today, { dateOf(it.runId, it.achievedAtMs) }, { nav.activity(it) }, back)
        ProfilePage.ACHIEVEMENTS -> AchievementsScreen(d.achievements, { a -> a.unlockedAtMs?.let { dateOf(a.runId, it) } }, d.today, { nav.activity(it) }, back)
        ProfilePage.UNITS -> UnitsScreen(s.unit, { u -> vm.change { it.copy(unit = u) } }, back)
        ProfilePage.PERMISSIONS -> {
            val permissions = rememberPermissions(app)
            PermissionsScreen(permissions.items, { permissions.allow(it) }, { activity?.open(app.permissions.appSettings()) }, back)
        }
        ProfilePage.COACH -> {
            val problem by app.coach.problem.collectAsStateWithLifecycle()
            LaunchedEffect(Unit) { app.coach.prepare() }
            CoachScreen(
                s.coach, s.unit, problem, { c -> vm.change { it.copy(coach = c) } }, { vm.coachSample(s.unit, s) },
                { activity?.open(Intent("com.android.settings.TTS_SETTINGS")) { activity.open(Intent(Settings.ACTION_SETTINGS)) } }, back,
            )
        }
        ProfilePage.RECORDING -> RecordingScreen(s, { next -> vm.change { next } }, { nav.settings(it.name) }, back)
        ProfilePage.ACCURACY -> AccuracyScreen(s.accuracy, { m -> vm.change { it.copy(accuracy = m) } }, back)
        ProfilePage.NOTIFICATIONS -> {
            val permissions = rememberPermissions(app)
            NotificationsScreen(s.notifications, permissions.state(PermissionKind.NOTIFICATIONS) == PermissionState.GRANTED, { n -> vm.change { it.copy(notifications = n) } }, { permissions.allow(PermissionKind.NOTIFICATIONS) }, back)
        }
        ProfilePage.SENSORS -> SensorsPage(app, s, vm, back)
        ProfilePage.BACKUP -> BackupPage(app, d, back)
        ProfilePage.PRIVACY -> {
            val scope = rememberCoroutineScope()
            var working by remember { mutableStateOf(false) }
            val export = rememberDataExport(app) { working = it }
            PrivacyScreen(s.privacy, s.unit, working, { p -> vm.change { it.copy(privacy = p) } }, { export() }, {
                working = true
                // Runs to the end even if the page is left meanwhile.
                app.scope.launch { app.deleteEverything() }.invokeOnCompletion { scope.launch { overlay.show("All data has been deleted") } }
            }, back)
        }
        ProfilePage.ABOUT -> {
            val licences by produceState(emptyList<Licence>()) { value = withContext(Dispatchers.IO) { readLicences(app.context) } }
            AboutScreen(BuildConfig.VERSION_NAME, licences, { premium = true }, { activity?.open(Intent(Intent.ACTION_VIEW, Uri.parse(MapStyle.WEBSITE))) }, back)
        }
    }
    IncludedSheet(premium) { premium = false }
}

/** Each file starts with the name, its author and the licence's short name on lines of their own. */
private fun readLicences(context: Context): List<Licence> = context.assets.list("licenses").orEmpty().sorted().mapNotNull { file ->
    val lines = context.assets.open("licenses/$file").bufferedReader().use { it.readLines() }
    if (lines.size < 4) null else Licence(lines[0], lines[1], lines[2], lines.drop(3).joinToString("\n").trim())
}

@Composable
private fun rememberPhotoActions(app: AppContainer, vm: ProfileViewModel): PhotoActions {
    val context = app.context
    val overlay = LocalOverlay.current
    val target = remember { File(context.cacheDir, "share/camera.jpg") }
    val uri = remember { FileProvider.getUriForFile(context, "${context.packageName}.files", target) }
    fun use(picture: Uri) = vm.setPhoto(picture) { overlay.show("This picture could not be read", isError = true) }
    val pick = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { if (it != null) use(it) }
    val take = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { done -> if (done) use(uri) }
    return remember {
        PhotoActions(
            onPick = { pick.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
            onTake = {
                target.parentFile?.mkdirs()
                try {
                    take.launch(uri)
                } catch (_: android.content.ActivityNotFoundException) {
                    overlay.show("No camera app was found")
                }
            },
            onRemove = { vm.setPhoto(null) {} },
            canTake = context.packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY),
        )
    }
}

// region Sensors

@SuppressLint("MissingPermission")
@Composable
private fun SensorsPage(app: AppContainer, s: AppSettings, vm: ProfileViewModel, onBack: () -> Unit) {
    val heart = app.heart
    val state by heart.state.collectAsStateWithLifecycle()
    val activity = LocalActivity.current
    val overlay = LocalOverlay.current
    // Bluetooth and permissions change outside the app, so they are read again whenever it returns.
    var look by remember { mutableIntStateOf(0) }
    val permissions = rememberPermissions(app) { look++ }
    var healthGranted by remember { mutableStateOf(false) }
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { look++ }
    LaunchedEffect(look) { healthGranted = app.health.isConnected() }

    val saved = s.heartSensor
    LifecycleStartEffect(saved) {
        app.tracking.sensorScreen = true
        if (saved != null && heart.isAllowed) heart.connect(saved)
        onStopOrDispose {
            app.tracking.sensorScreen = false
            heart.stopScan()
            if (!app.tracking.isRecording) heart.disconnect()
        }
    }

    val allowBluetooth = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { answer ->
        look++
        if (answer.values.any { !it } && activity != null && heart.permissions.none(activity::shouldShowRequestPermissionRationale)) activity.open(app.permissions.appSettings())
    }
    val turnOn = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { if (it.resultCode == RESULT_OK) look++ }
    val allowHealth = rememberLauncherForActivityResult(app.health.requestContract()) { granted ->
        look++
        if (granted.isEmpty()) overlay.show("Health Connect is not allowed yet") else vm.change { it.copy(syncHealthConnect = true) }
    }

    @Suppress("UNUSED_EXPRESSION") look
    SensorsScreen(
        SensorsState(
            hasBluetooth = heart.isSupported, bluetoothOn = heart.isOn, bluetoothAllowed = heart.isAllowed, saved = saved, connected = state.connected, heartRate = state.bpm, batteryPercent = state.batteryPercent,
            scanning = state.scanning, found = state.found, hasStepCounter = app.motion.hasSteps, stepsAllowed = app.motion.stepsAllowed, hasBarometer = app.motion.hasBarometer,
            health = app.health.status, healthConnected = s.syncHealthConnect && healthGranted,
        ),
        SensorsActions(
            onAllowBluetooth = { allowBluetooth.launch(heart.permissions.toTypedArray()) },
            onTurnOnBluetooth = {
                try {
                    turnOn.launch(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE))
                } catch (_: android.content.ActivityNotFoundException) {
                    activity?.open(Intent(Settings.ACTION_BLUETOOTH_SETTINGS))
                }
            },
            onScan = { heart.startScan() },
            onStopScan = { heart.stopScan() },
            onUse = { sensor -> heart.stopScan(); vm.change { it.copy(heartSensor = sensor) } },
            onForget = { heart.disconnect(); vm.change { it.copy(heartSensor = null) } },
            onAllowSteps = { permissions.allow(PermissionKind.ACTIVITY) },
            onHealth = { on -> if (on) allowHealth.launch(app.health.permissions) else vm.change { it.copy(syncHealthConnect = false) } },
            onInstallHealth = { activity?.open(app.health.installIntent()) { activity.open(Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=com.google.android.apps.healthdata"))) } },
            onBack = onBack,
        ),
    )
}

// endregion

// region Backup

@Composable
private fun BackupPage(app: AppContainer, d: ProfileViewModel.Data, onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    val overlay = LocalOverlay.current
    var working by remember { mutableStateOf<String?>(null) }
    fun run(what: String, block: suspend () -> String) {
        if (working != null) return
        working = what
        scope.launch {
            // The work itself belongs to the app, so leaving the page cannot cut a file in half.
            val result = app.scope.run { MutableStateFlow<Pair<String, Boolean>?>(null).also { out ->
                launch {
                    out.value = try {
                        block() to false
                    } catch (e: BackupException) {
                        (e.message ?: "This did not work") to true
                    } catch (_: IOException) {
                        "This did not work. Is there enough space?" to true
                    } catch (_: SecurityException) {
                        "This file may not be opened." to true
                    }
                }
            } }
            result.collect { r ->
                if (r != null && working != null) {
                    working = null
                    overlay.show(r.first, isError = r.second)
                }
            }
        }
    }
    val create = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri ->
        if (uri != null) run("backup") { app.backup.backup(uri).let { "Backup saved with $it ${if (it == 1) "activity" else "activities"}" } }
    }
    val choose = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) run("restore") {
            val r = app.backup.restore(uri)
            buildList {
                add(if (r.added == 1) "1 activity added" else "${r.added} activities added")
                if (r.alreadyThere > 0) add("${r.alreadyThere} already here")
                if (r.damaged > 0) add("${r.damaged} damaged")
            }.joinToString(", ")
        }
    }
    val last = d.settings.lastBackupMs.takeIf { it > 0 }?.let { Formats.dayAndTime(LocalDateTime.ofInstant(Instant.ofEpochMilli(it), ZoneId.systemDefault())) }
    BackupScreen(
        BackupState(last, d.activities.size, working),
        { create.launch("imran-runner-backup-${d.today}.zip") },
        // Some file managers do not know that a .zip is a ZIP file, so all files can be chosen.
        { choose.launch(arrayOf("application/zip", "application/x-zip-compressed", "application/octet-stream")) }, onBack,
    )
}

// endregion

// region GPS help

@Composable
fun GpsHelpRoute(app: AppContainer, nav: Navigator) {
    val gps by app.tracking.gps.collectAsStateWithLifecycle()
    val settings by app.settings.settings.collectAsStateWithLifecycle(AppSettings())
    val activity = LocalActivity.current
    val permissions = rememberPermissions(app)
    LifecycleStartEffect(Unit) {
        app.tracking.watch(true)
        onStopOrDispose { app.tracking.watch(false) }
    }
    val access = app.access
    // Read again on every change of the signal, so a switch in Android's quick settings shows at once.
    val checks = remember(gps, permissions.items) {
        GpsChecks(gps, access.hasCoarse || access.hasFine, access.hasFine, access.isOn, access.hasReceiver, app.permissions.isPowerSaving, permissions.state(PermissionKind.LOCATION) == PermissionState.SETTINGS)
    }
    GpsHelpScreen(
        checks, settings.unit,
        GpsHelpActions(
            onAllow = { permissions.allow(PermissionKind.LOCATION) },
            onAppSettings = { activity?.open(app.permissions.appSettings()) },
            onLocationSettings = { activity?.open(app.permissions.locationSettings()) },
            onBatterySettings = { activity?.open(Intent(Settings.ACTION_BATTERY_SAVER_SETTINGS)) { activity.open(Intent(Settings.ACTION_SETTINGS)) } },
            onBack = { nav.back() },
        ),
    )
}

// endregion

// region Onboarding

class OnboardingViewModel(private val app: AppContainer) : ViewModel() {
    private val _draft = MutableStateFlow(OnboardingDraft(unit = usualUnit()))
    val draft: StateFlow<OnboardingDraft> = _draft.asStateFlow()

    fun set(d: OnboardingDraft) { _draft.value = d }

    fun finish(onDone: () -> Unit) {
        viewModelScope.launch {
            val d = _draft.value
            val weekly = suggestedWeeklyGoal(d.profile.level, d.unit)
            // A month is a little over four weeks; rounded to a number people would choose themselves.
            val monthly = d.unit.toMeters((d.unit.toUnits(weekly) * 4.3 / 10).roundToInt().coerceAtLeast(1) * 10.0)
            app.settings.updateProfile { d.profile.copy(name = d.profile.name.trim(), joinedAtMs = System.currentTimeMillis()) }
            app.settings.updateSettings { it.copy(unit = d.unit, weeklyGoalM = weekly, monthlyGoalM = monthly, onboarded = true) }
            onDone()
        }
    }

    /** Miles are the everyday unit in the United States, the United Kingdom, Liberia and Myanmar. */
    private fun usualUnit() = if (app.context.resources.configuration.locales[0].country in setOf("US", "GB", "LR", "MM")) UnitSystem.IMPERIAL else UnitSystem.METRIC
}

@Composable
fun OnboardingRoute(app: AppContainer, nav: Navigator) {
    val vm = viewModel { OnboardingViewModel(app) }
    val draft by vm.draft.collectAsStateWithLifecycle()
    val permissions = rememberPermissions(app)
    OnboardingScreen(draft, LocalDate.now().year, permissions.items, { vm.set(it) }, { permissions.allow(it) }, { nav.back() }, { vm.finish { nav.enter() } })
}

// endregion
