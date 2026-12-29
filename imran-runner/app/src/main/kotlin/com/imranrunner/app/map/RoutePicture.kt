package com.imranrunner.app.map

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import com.imranrunner.app.model.MapLayers
import com.imranrunner.app.ui.components.MapCredit
import com.imranrunner.app.ui.components.RouteShape
import com.imranrunner.app.ui.components.drawMarker
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.geo.GeoPoint
import com.imranrunner.core.geo.RouteCamera
import kotlin.math.roundToInt

/** The route of a finished activity over the real map; without a connection, over a plain surface. */
@Composable
fun RoutePicture(route: RouteShape, pictures: MapPictures, layers: MapLayers, modifier: Modifier = Modifier) {
    val density = LocalDensity.current.density
    BoxWithConstraints(modifier.clipToBounds().background(Palette.MapLand).semantics { contentDescription = "Map of your route" }) {
        val width = maxWidth.value.roundToInt()
        val height = maxHeight.value.roundToInt()
        val camera = remember(route, width, height) { route.bounds?.takeIf { width > 60 && height > 60 }?.let { RouteCamera.fit(it, width.toDouble(), height.toDouble(), 30.0) } }
        var map by remember(camera, layers) { mutableStateOf<ImageBitmap?>(null) }
        LaunchedEffect(camera, layers) { if (camera != null) map = pictures.picture(camera, layers, density) }
        val shown by animateFloatAsState(if (map != null) 1f else 0f, tween(260), label = "map")
        Canvas(Modifier.fillMaxSize()) {
            map?.let { drawImage(it, IntOffset.Zero, IntSize(it.width, it.height), IntOffset.Zero, IntSize(size.width.roundToInt(), size.height.roundToInt()), alpha = shown) }
            if (camera == null) return@Canvas
            fun at(p: GeoPoint) = Offset(camera.screenX(p).toFloat() * density, camera.screenY(p).toFloat() * density)
            val path = Path()
            for (line in route.segments) line.forEachIndexed { i, p -> at(p).let { if (i == 0) path.moveTo(it.x, it.y) else path.lineTo(it.x, it.y) } }
            drawPath(path, Palette.Background.copy(alpha = 0.55f), style = Stroke(7.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
            drawPath(path, Palette.Lime, style = Stroke(4.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
            route.start?.let { drawMarker(at(it), 6.dp.toPx()) }
            route.end?.let { drawMarker(at(it), 9.dp.toPx(), target = true) }
        }
        if (map != null) Box(Modifier.align(Alignment.BottomStart)) { MapCredit() }
    }
}
