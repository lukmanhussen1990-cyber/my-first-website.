package com.imranrunner.app.map

import android.annotation.SuppressLint
import android.content.Context
import android.location.Location
import android.os.SystemClock
import android.view.Gravity
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.imranrunner.app.R
import com.imranrunner.app.model.MapLayers
import com.imranrunner.app.tracking.LivePosition
import com.imranrunner.app.tracking.LiveRoute
import com.imranrunner.app.ui.components.MapCredit
import com.imranrunner.app.ui.components.RouteShape
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.geo.GeoBounds
import com.imranrunner.core.geo.GeoPoint
import com.imranrunner.core.geo.Mercator
import kotlin.math.abs
import org.maplibre.android.camera.CameraPosition
import org.maplibre.android.camera.CameraUpdateFactory
import org.maplibre.android.geometry.LatLng
import org.maplibre.android.geometry.LatLngBounds
import org.maplibre.android.location.LocationComponentActivationOptions
import org.maplibre.android.location.LocationComponentOptions
import org.maplibre.android.location.OnCameraTrackingChangedListener
import org.maplibre.android.location.modes.CameraMode
import org.maplibre.android.location.modes.RenderMode
import org.maplibre.android.maps.MapLibreMap
import org.maplibre.android.maps.MapLibreMapOptions
import org.maplibre.android.maps.MapView
import org.maplibre.android.maps.Style
import org.maplibre.android.style.layers.CircleLayer
import org.maplibre.android.style.layers.LineLayer
import org.maplibre.android.style.layers.Property
import org.maplibre.android.style.layers.PropertyFactory.circleColor
import org.maplibre.android.style.layers.PropertyFactory.circleRadius
import org.maplibre.android.style.layers.PropertyFactory.circleStrokeColor
import org.maplibre.android.style.layers.PropertyFactory.circleStrokeWidth
import org.maplibre.android.style.layers.PropertyFactory.lineCap
import org.maplibre.android.style.layers.PropertyFactory.lineColor
import org.maplibre.android.style.layers.PropertyFactory.lineJoin
import org.maplibre.android.style.layers.PropertyFactory.lineOpacity
import org.maplibre.android.style.layers.PropertyFactory.lineWidth
import org.maplibre.android.style.sources.GeoJsonSource
import org.maplibre.geojson.Feature
import org.maplibre.geojson.FeatureCollection
import org.maplibre.geojson.LineString
import org.maplibre.geojson.Point

/** What the buttons around a map need to know about it, and the one thing they can ask of it. */
@Stable
class RunMapState(following: Boolean = true) {
    /** True while the map moves along with the runner; dragging it switches this off. */
    var following by mutableStateOf(following)
    var metersPerDp by mutableStateOf<Double?>(null)
        internal set
    internal var requests by mutableIntStateOf(0)

    /** Back to the runner, also when the map was only zoomed away. */
    fun recenter() {
        following = true
        requests++
    }

    /** Shows the whole route again. */
    fun showAll() {
        following = false
        requests++
    }
}

/**
 * The live map. It draws the recorded line in lime and follows the runner. Without a connection it
 * shows whatever was stored earlier, and the line and position work regardless.
 */
@Composable
fun RunMap(
    state: RunMapState,
    layers: MapLayers,
    modifier: Modifier = Modifier,
    route: LiveRoute = LiveRoute(),
    position: LivePosition? = null,
    pastRoutes: List<RouteShape> = emptyList(),
    /** Draws a start and a finish instead of a moving runner. */
    finished: Boolean = false,
    credit: Alignment = Alignment.BottomStart,
) {
    val context = LocalContext.current
    val binder = remember { MapBinder(context, state) }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> binder.onLifecycle(event) }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }
    DisposableEffect(Unit) { onDispose { binder.destroy() } }
    Box(modifier) {
        AndroidView({ binder.view }, Modifier.fillMaxSize())
        MapCredit(Modifier.align(credit))
    }
    LaunchedEffect(layers) { binder.setLayers(layers) }
    LaunchedEffect(route, finished) { binder.setRoute(route, finished) }
    LaunchedEffect(position) { binder.setPosition(position) }
    LaunchedEffect(if (layers.pastRoutes) pastRoutes else null) { binder.setPastRoutes(if (layers.pastRoutes) pastRoutes else emptyList()) }
    LaunchedEffect(state.following, state.requests) { binder.applyCamera(animate = true) }
}

/** Keeps the map library's objects in step with the app's state. Main thread only. */
@SuppressLint("MissingPermission")
private class MapBinder(private val context: Context, private val state: RunMapState) {
    val view: MapView
    private var map: MapLibreMap? = null
    private var style: Style? = null
    private var layers = MapLayers()
    private var shownStyle: String? = null
    private var route = LiveRoute()
    private var drawnPieces = -1
    private var finished = false
    private var position: LivePosition? = null
    private var past = emptyList<RouteShape>()
    private var cameraSet = false
    private var stage = Lifecycle.State.INITIALIZED
    private val density = context.resources.displayMetrics.density

    init {
        MapEngine.start(context)
        val options = MapLibreMapOptions.createFromAttributes(context)
            // A texture can be clipped to rounded corners and faded, which a plain surface cannot.
            .textureMode(true)
            .foregroundLoadColor(Palette.MapLand.toArgb())
            .logoEnabled(false)
            .attributionEnabled(false)
            .compassGravity(Gravity.TOP or Gravity.START)
            .tiltGesturesEnabled(false)
            .minZoomPreference(2.0)
            .maxZoomPreference(19.5)
        view = MapView(context, options)
        view.onCreate(null)
        view.setMaximumFps(30)
        view.getMapAsync { m ->
            map = m
            m.uiSettings.setCompassMargins(px(10), px(10), 0, 0)
            m.addOnCameraMoveListener(::measure)
            m.addOnCameraIdleListener(::measure)
            loadStyle()
        }
    }

    // region Lifecycle

    fun onLifecycle(event: Lifecycle.Event) {
        when (event) {
            Lifecycle.Event.ON_START -> if (stage < Lifecycle.State.STARTED) { view.onStart(); stage = Lifecycle.State.STARTED }
            Lifecycle.Event.ON_RESUME -> if (stage < Lifecycle.State.RESUMED) { view.onResume(); stage = Lifecycle.State.RESUMED }
            Lifecycle.Event.ON_PAUSE -> if (stage >= Lifecycle.State.RESUMED) { view.onPause(); stage = Lifecycle.State.STARTED }
            Lifecycle.Event.ON_STOP -> if (stage >= Lifecycle.State.STARTED) { view.onStop(); stage = Lifecycle.State.CREATED }
            else -> Unit
        }
    }

    fun destroy() {
        onLifecycle(Lifecycle.Event.ON_PAUSE)
        onLifecycle(Lifecycle.Event.ON_STOP)
        map = null
        style = null
        view.onDestroy()
    }

    // endregion

    // region Input from the screen

    fun setLayers(next: MapLayers) {
        layers = next
        loadStyle()
    }

    fun setRoute(next: LiveRoute, done: Boolean) {
        val restarted = next.pieces.size < route.pieces.size
        route = next
        if (done != finished || restarted) drawnPieces = -1
        finished = done
        drawRoute()
        if (!cameraSet) applyCamera(animate = false)
    }

    fun setPosition(next: LivePosition?) {
        position = next
        drawPosition()
        if (!cameraSet) applyCamera(animate = false)
    }

    fun setPastRoutes(next: List<RouteShape>) {
        past = next
        drawPast()
    }

    // endregion

    private fun loadStyle() {
        val m = map ?: return
        val json = MapStyle.json(layers)
        if (json == shownStyle) return
        shownStyle = json
        style = null
        m.setStyle(Style.Builder().fromJson(json)) { s ->
            style = s
            addLayers(s)
            drawnPieces = -1
            drawRoute()
            drawPast()
            startMarker(m, s)
            drawPosition()
            applyCamera(animate = false)
        }
    }

    private fun addLayers(s: Style) {
        val lime = Palette.Lime.toArgb()
        val dark = Palette.Background.toArgb()
        for (id in listOf(PAST, DONE, TIP, ENDS)) s.addSource(GeoJsonSource(id))
        fun line(id: String, source: String, color: Int, width: Float, opacity: Float) = s.addLayerBelow(
            LineLayer(id, source).withProperties(lineColor(color), lineWidth(width), lineOpacity(opacity), lineCap(Property.LINE_CAP_ROUND), lineJoin(Property.LINE_JOIN_ROUND)), MapStyle.FIRST_LABEL,
        )
        line("past-line", PAST, lime, 2.4f, 0.28f)
        // A dark edge separates the line from bright streets and from itself on out-and-back routes.
        line("done-edge", DONE, dark, 7.5f, 0.6f)
        line("tip-edge", TIP, dark, 7.5f, 0.6f)
        line("done-line", DONE, lime, 4.6f, 1f)
        line("tip-line", TIP, lime, 4.6f, 1f)
        s.addLayer(CircleLayer("ends-ring", ENDS).withProperties(circleRadius(5.5f), circleColor(lime), circleStrokeColor(android.graphics.Color.WHITE), circleStrokeWidth(2.5f)))
    }

    // region Drawing

    private fun drawRoute() {
        val s = style ?: return
        if (route.pieces.size != drawnPieces) {
            drawnPieces = route.pieces.size
            s.getSourceAs<GeoJsonSource>(DONE)?.setGeoJson(collection(route.pieces))
        }
        s.getSourceAs<GeoJsonSource>(TIP)?.setGeoJson(collection(listOf(route.tip)))
        val ends = if (finished) listOfNotNull(route.start, route.end) else listOfNotNull(route.start)
        s.getSourceAs<GeoJsonSource>(ENDS)?.setGeoJson(FeatureCollection.fromFeatures(ends.map { Feature.fromGeometry(point(it)) }))
    }

    private fun drawPast() {
        style?.getSourceAs<GeoJsonSource>(PAST)?.setGeoJson(collection(past.flatMap { it.segments }))
    }

    private fun startMarker(m: MapLibreMap, s: Style) {
        if (finished) return
        val lime = Palette.Lime.toArgb()
        val look = LocationComponentOptions.builder(context)
            .foregroundDrawable(R.drawable.map_position)
            .foregroundDrawableStale(R.drawable.map_position)
            .backgroundDrawable(R.drawable.map_position_shadow)
            .backgroundDrawableStale(R.drawable.map_position_shadow)
            .bearingDrawable(R.drawable.map_position_heading)
            .gpsDrawable(R.drawable.map_position)
            .accuracyColor(lime)
            .accuracyAlpha(0.16f)
            .elevation(0f)
            .enableStaleState(false)
            .compassAnimationEnabled(false)
            .trackingGesturesManagement(true)
            .trackingAnimationDurationMultiplier(1f)
            .build()
        m.locationComponent.apply {
            activateLocationComponent(LocationComponentActivationOptions.builder(context, s).locationComponentOptions(look).useDefaultLocationEngine(false).build())
            isLocationComponentEnabled = position != null
            renderMode = RenderMode.NORMAL
            setMaxAnimationFps(30)
            removeOnCameraTrackingChangedListener(tracking)
            addOnCameraTrackingChangedListener(tracking)
        }
    }

    private val tracking = object : OnCameraTrackingChangedListener {
        override fun onCameraTrackingDismissed() { state.following = false }
        override fun onCameraTrackingChanged(mode: Int) = Unit
    }

    private fun drawPosition() {
        val m = map ?: return
        if (style == null || finished || !m.locationComponent.isLocationComponentActivated) return
        val p = position
        m.locationComponent.isLocationComponentEnabled = p != null
        if (p == null) return
        m.locationComponent.forceLocationUpdate(
            Location("imran-runner").apply {
                latitude = p.point.latitude
                longitude = p.point.longitude
                accuracy = p.accuracyM.toFloat()
                p.bearingDeg?.let { bearing = it.toFloat() }
                time = System.currentTimeMillis()
                elapsedRealtimeNanos = SystemClock.elapsedRealtimeNanos()
            },
        )
    }

    // endregion

    // region Camera

    fun applyCamera(animate: Boolean) {
        val m = map ?: return
        if (style == null) return
        if (state.following && !finished) follow(m, animate) else showWhole(m, animate)
        measure()
    }

    private fun follow(m: MapLibreMap, animate: Boolean) {
        val p = position ?: return
        val zoom = if (cameraSet) m.cameraPosition.zoom.coerceIn(14.5, 18.5) else START_ZOOM
        if (!animate || !cameraSet) m.moveCamera(CameraUpdateFactory.newLatLngZoom(LatLng(p.point.latitude, p.point.longitude), zoom))
        cameraSet = true
        if (!m.locationComponent.isLocationComponentActivated) return
        m.locationComponent.isLocationComponentEnabled = true
        m.locationComponent.setCameraMode(CameraMode.TRACKING, if (animate) 500L else 0L, zoom, null, null, null)
    }

    private fun showWhole(m: MapLibreMap, animate: Boolean) {
        if (m.locationComponent.isLocationComponentActivated) m.locationComponent.cameraMode = CameraMode.NONE
        val all = route.pieces.flatten() + route.tip
        // Without a single request the map stays where the runner's finger put it.
        if (cameraSet && state.requests == shownRequests && !finished) return
        shownRequests = state.requests
        val bounds = GeoBounds.of(all)
        if (bounds == null) {
            position?.let { m.moveCamera(CameraUpdateFactory.newLatLngZoom(LatLng(it.point.latitude, it.point.longitude), START_ZOOM)); cameraSet = true }
            return
        }
        val target = m.getCameraForLatLngBounds(
            LatLngBounds.from(bounds.north, bounds.east, bounds.south, bounds.west), intArrayOf(px(34), px(44), px(34), px(44)),
        ) ?: return
        val camera = CameraPosition.Builder(target).zoom(target.zoom.coerceAtMost(17.0)).bearing(0.0).build()
        val update = CameraUpdateFactory.newCameraPosition(camera)
        if (animate && cameraSet) m.animateCamera(update, 450) else m.moveCamera(update)
        cameraSet = true
    }

    private var shownRequests = -1

    private fun measure() {
        val camera = map?.cameraPosition ?: return
        val target = camera.target ?: return
        val next = Mercator.metersPerPixel(target.latitude, camera.zoom)
        val old = state.metersPerDp
        // The ruler would redraw on every frame of a pinch for differences nobody can see.
        if (old == null || abs(next / old - 1) > 0.01) state.metersPerDp = next
    }

    // endregion

    private fun px(dp: Int) = (dp * density).toInt()
    private fun point(p: GeoPoint): Point = Point.fromLngLat(p.longitude, p.latitude)
    private fun collection(lines: List<List<GeoPoint>>): FeatureCollection = FeatureCollection.fromFeatures(
        lines.filter { it.isNotEmpty() }.map { line ->
            // A line needs two points; a single one is drawn as a dot of the same width.
            val points = line.map(::point)
            Feature.fromGeometry(LineString.fromLngLats(if (points.size == 1) points + points else points))
        },
    )

    private companion object {
        const val START_ZOOM = 16.0
        const val PAST = "past"
        const val DONE = "done"
        const val TIP = "tip"
        const val ENDS = "ends"
    }
}
