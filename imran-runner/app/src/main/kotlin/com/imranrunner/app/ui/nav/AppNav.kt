package com.imranrunner.app.ui.nav

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.imranrunner.app.MainActivity
import com.imranrunner.app.data.Interrupted
import com.imranrunner.app.di.AppContainer
import com.imranrunner.app.model.GpsProblem
import com.imranrunner.app.notify.Notifications
import com.imranrunner.app.tracking.TrackingService
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.LocalOverlay
import com.imranrunner.app.ui.components.Tab
import com.imranrunner.app.ui.components.TextAction
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.screens.Celebration
import com.imranrunner.app.ui.screens.ProfilePage
import com.imranrunner.app.ui.screens.WelcomeScreen
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.analysis.Achievement
import com.imranrunner.core.format.Formats
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch

private const val WELCOME = "welcome"
private const val ONBOARDING = "onboarding"
private const val HOME = "home"
private const val RUN = "run"
private const val HISTORY = "history"
private const val PROFILE = "profile"

/** Every way from one page to another. */
@Stable
class Navigator(private val nav: NavHostController) {
    /** During a transition the old page still receives touches; a second one must not leave two pages. */
    private val settled: Boolean get() = nav.currentBackStackEntry?.lifecycle?.currentState?.isAtLeast(Lifecycle.State.RESUMED) != false

    fun back() { if (settled && !nav.popBackStack()) home() }
    fun home() = tab(Tab.HOME)

    fun tab(tab: Tab) = nav.navigate(
        when (tab) {
            Tab.HOME -> HOME
            Tab.RUN -> RUN
            Tab.HISTORY -> HISTORY
            Tab.PROFILE -> PROFILE
        },
    ) {
        popUpTo(HOME) { saveState = true }
        launchSingleTop = true
        restoreState = tab != Tab.HOME
    }

    fun run() = tab(Tab.RUN)
    fun activity(id: Long) = open("activity/$id")
    fun map(id: Long) = open("map/$id")
    fun share(id: Long) = open("share/$id")
    fun stats() = open("stats")
    fun gpsHelp() = open("gps")
    fun settings(page: String) = open("page/$page")
    fun onboarding() = open(ONBOARDING)

    /** The summary takes the place of the run that has just ended. */
    fun finished(id: Long) = nav.navigate("activity/$id") {
        popUpTo(HOME)
        launchSingleTop = true
    }

    /** From the welcome pages into the app, without a way back. */
    fun enter() = nav.navigate(HOME) { popUpTo(nav.graph.id) { inclusive = true } }
    fun startOver() = nav.navigate(WELCOME) { popUpTo(nav.graph.id) { inclusive = true } }

    private fun open(route: String) { if (settled) nav.navigate(route) { launchSingleTop = true } }
}

@Composable
fun AppNav(app: AppContainer, onboarded: Boolean, opening: String?, onOpened: () -> Unit) {
    val controller = rememberNavController()
    val nav = remember(controller) { Navigator(controller) }
    val start = remember { if (onboarded) HOME else WELCOME }
    var earned by remember { mutableStateOf<List<Achievement>>(emptyList()) }

    NavHost(
        controller, start, Modifier.fillMaxSize().background(Palette.Background),
        enterTransition = { if (targetState.destination.route.isTab()) fadeIn(tween(200)) else slideInHorizontally(tween(260, easing = FastOutSlowInEasing)) { it / 6 } + fadeIn(tween(200)) },
        exitTransition = { fadeOut(tween(160)) },
        popEnterTransition = { fadeIn(tween(200)) },
        popExitTransition = { if (initialState.destination.route.isTab()) fadeOut(tween(160)) else slideOutHorizontally(tween(220, easing = FastOutSlowInEasing)) { it / 6 } + fadeOut(tween(160)) },
    ) {
        composable(WELCOME) { WelcomeScreen { nav.onboarding() } }
        composable(ONBOARDING) { OnboardingRoute(app, nav) }
        composable(HOME) { HomeRoute(app, nav) }
        composable(RUN) { RunRoute(app, viewModel { RunViewModel(app) }, nav) }
        composable(HISTORY) { HistoryRoute(app, nav) }
        composable(PROFILE) { ProfileRoute(app, nav) }
        composable("stats") { StatsRoute(app, nav) }
        composable("gps") { GpsHelpRoute(app, nav) }
        val id = listOf(navArgument("id") { type = NavType.LongType })
        composable("activity/{id}", id) { ActivityRoute(app, it.arguments?.getLong("id") ?: 0, nav) { r -> earned = r.achievements } }
        composable("map/{id}", id) { MapRoute(app, it.arguments?.getLong("id") ?: 0, nav) }
        composable("share/{id}", id) { ShareRoute(app, it.arguments?.getLong("id") ?: 0, nav) }
        composable("page/{page}") { entry ->
            val page = ProfilePage.entries.firstOrNull { it.name == entry.arguments?.getString("page") } ?: ProfilePage.UNITS
            PageRoute(app, page, nav)
        }
    }

    // "Delete all data" also ends the introduction's result, wherever it was pressed.
    var known by rememberSaveable { mutableStateOf(onboarded) }
    LaunchedEffect(onboarded) {
        if (known && !onboarded) nav.startOver()
        known = onboarded
    }
    LaunchedEffect(opening) {
        if (opening == null) return@LaunchedEffect
        if (onboarded) when (opening) {
            MainActivity.OPEN_RUN -> nav.run()
            MainActivity.OPEN_ACHIEVEMENTS -> { nav.tab(Tab.PROFILE); nav.settings(ProfilePage.ACHIEVEMENTS.name) }
            MainActivity.OPEN_STATS -> { nav.tab(Tab.HISTORY); nav.stats() }
            MainActivity.OPEN_HOME -> nav.home()
        }
        onOpened()
    }
    if (onboarded) UnfinishedBusiness(app, nav)
    Celebration(earned) { earned = emptyList() }
}

private fun String?.isTab() = this == HOME || this == RUN || this == HISTORY || this == PROFILE

/** Once per start: a recording that was cut off, or a finished one that was never saved. */
@Composable
private fun UnfinishedBusiness(app: AppContainer, nav: Navigator) {
    val context = LocalContext.current
    val overlay = LocalOverlay.current
    val scope = rememberCoroutineScope()
    val live by app.tracking.stats.collectAsStateWithLifecycle()
    var checked by rememberSaveable { mutableStateOf(false) }
    var cutOff by remember { mutableStateOf<Interrupted?>(null) }
    var visible by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        if (checked) return@LaunchedEffect
        // The recording service may already be bringing the run back by itself.
        delay(700)
        cutOff = app.tracking.interrupted()
        visible = cutOff != null
        checked = true
        if (cutOff == null && !app.tracking.isRecording) {
            app.activities.everything.filterNotNull().first().firstOrNull { !it.saved }?.let { nav.activity(it.id) }
        }
    }
    LaunchedEffect(live == null) { if (live != null) visible = false }
    val from = cutOff ?: return
    fun act(block: suspend () -> Unit) {
        visible = false
        Notifications.clearInterrupted(context)
        scope.launch { block() }
    }
    val c = from.checkpoint
    val noun = c.config.activity.noun
    AppSheet(visible, { visible = false }, "Your $noun was interrupted") {
        Text(
            "The phone closed the app while it was recording. ${Formats.distance(c.distanceM, c.config.unit)} ${c.config.unit.distanceLabel} are safe. What would you like to do?",
            style = AppType.body, color = Palette.TextSecondary,
        )
        BigButton(
            "CONTINUE", {
                if (app.access.problem().let { it == GpsProblem.PERMISSION || it == GpsProblem.APPROXIMATE_ONLY }) {
                    nav.gpsHelp()
                } else act {
                    // It comes back paused, so the way covered since then is not counted by accident.
                    if (app.tracking.recover(from, keepRecording = false)) TrackingService.start(context)
                    nav.run()
                }
            },
            Modifier.padding(top = 18.dp).fillMaxWidth(), icon = AppIcons.Play,
        )
        GreyButton("FINISH NOW", { act { app.tracking.finishInterrupted(from)?.let { nav.activity(it.id) } } }, Modifier.padding(top = 10.dp).fillMaxWidth(), icon = AppIcons.Flag)
        TextAction("DISCARD IT", { act { app.tracking.discardInterrupted(from); overlay.show("Activity discarded") } }, Modifier.padding(top = 6.dp).fillMaxWidth(), color = Palette.Danger)
    }
}
