package com.imranrunner.app.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape as Shapes
import com.imranrunner.core.geo.GeoBounds
import com.imranrunner.core.geo.GeoPoint
import com.imranrunner.core.geo.PolylineCodec
import com.imranrunner.core.geo.RouteCamera
import com.imranrunner.core.geo.ScaleBar
import kotlin.math.max
import kotlin.math.roundToInt

/** A recorded route, simplified for small pictures. Pauses split it into segments. */
@Immutable
class RouteShape(val segments: List<List<GeoPoint>>) {
    val isEmpty: Boolean = segments.all { it.isEmpty() }
    val bounds: GeoBounds? = GeoBounds.of(segments.flatten())
    val start: GeoPoint? = segments.firstOrNull { it.isNotEmpty() }?.first()
    val end: GeoPoint? = segments.lastOrNull { it.isNotEmpty() }?.last()

    companion object {
        val Empty = RouteShape(emptyList())
        fun decode(encoded: String) = if (encoded.isEmpty()) Empty else RouteShape(PolylineCodec.decodeSegments(encoded))
    }
}

/** Thumbnails are laid out on this fixed canvas, so the map picture and the line always agree. */
object ThumbnailFrame {
    const val WIDTH = 264
    const val HEIGHT = 204
    private const val PADDING = 26.0

    /** Fits the route into the middle square, because narrow cards cut off the sides of the picture. */
    fun camera(bounds: GeoBounds): RouteCamera = RouteCamera.fit(bounds, HEIGHT.toDouble(), HEIGHT.toDouble(), PADDING).copy(width = WIDTH.toDouble())
}

/**
 * A route as a small picture. [map] is a rendered map of exactly [ThumbnailFrame.camera]; without one
 * (never been online there) the true route is drawn on a plain dark surface.
 */
@Composable
fun RouteThumbnail(route: RouteShape, map: ImageBitmap?, modifier: Modifier = Modifier, stroke: Dp = 2.6.dp, marker: Boolean = false, shape: Shape = Shapes.Small, description: String = "Route") {
    val path = remember(route) { route.bounds?.let { projected(route, ThumbnailFrame.camera(it)) } }
    Canvas(modifier.clip(shape).background(Palette.MapLand).semantics { contentDescription = description }) {
        val scale = max(size.width / ThumbnailFrame.WIDTH, size.height / ThumbnailFrame.HEIGHT)
        val dx = (size.width - ThumbnailFrame.WIDTH * scale) / 2
        val dy = (size.height - ThumbnailFrame.HEIGHT * scale) / 2
        if (map != null) {
            drawImage(
                map, IntOffset.Zero, IntSize(map.width, map.height),
                IntOffset(dx.roundToInt(), dy.roundToInt()), IntSize((ThumbnailFrame.WIDTH * scale).roundToInt(), (ThumbnailFrame.HEIGHT * scale).roundToInt()),
                filterQuality = FilterQuality.Medium,
            )
        }
        if (path == null) return@Canvas
        drawRoute(path, scale, dx, dy, stroke.toPx())
        if (marker) path.last?.let { drawMarker(Offset(it.x * scale + dx, it.y * scale + dy), 5.5.dp.toPx(), target = true) }
    }
}

internal class ProjectedRoute(val lines: List<FloatArray>) {
    val first: Offset? get() = lines.firstOrNull()?.let { Offset(it[0], it[1]) }
    val last: Offset? get() = lines.lastOrNull()?.let { Offset(it[it.size - 2], it[it.size - 1]) }
}

internal fun projected(route: RouteShape, camera: RouteCamera) = ProjectedRoute(
    route.segments.filter { it.isNotEmpty() }.map { s ->
        FloatArray(s.size * 2) { i -> (if (i % 2 == 0) camera.screenX(s[i / 2]) else camera.screenY(s[i / 2])).toFloat() }
    },
)

private fun DrawScope.drawRoute(route: ProjectedRoute, scale: Float, dx: Float, dy: Float, width: Float) {
    val path = Path()
    for (line in route.lines) {
        path.moveTo(line[0] * scale + dx, line[1] * scale + dy)
        for (i in 2 until line.size step 2) path.lineTo(line[i] * scale + dx, line[i + 1] * scale + dy)
        // A single point has no length; a tiny line keeps it visible as a dot.
        if (line.size == 2) path.lineTo(line[0] * scale + dx + 0.1f, line[1] * scale + dy)
    }
    drawPath(path, Palette.Lime, style = Stroke(width, cap = StrokeCap.Round, join = StrokeJoin.Round))
}

fun DrawScope.drawMarker(at: Offset, radius: Float, target: Boolean = false) {
    drawCircle(Color.White, radius, at)
    drawCircle(Palette.Lime, radius * 0.72f, at)
    if (target) drawCircle(Palette.Background, radius * 0.36f, at)
}

/** The ruler on the map: 0, half way and full length. */
@Composable
fun MapRuler(metersPerDp: Double, metric: Boolean, modifier: Modifier = Modifier, maxWidth: Dp = 112.dp) {
    val bar = remember(metersPerDp, metric) { ScaleBar.fit(metersPerDp, maxWidth.value.toDouble(), metric) } ?: return
    val style = AppType.tiny.copy(fontSize = 10.5.sp, fontWeight = FontWeight.SemiBold)
    val width = bar.widthDp.dp
    // On a short ruler the middle label would run into its neighbours.
    val half = bar.widthDp >= 84
    Column(modifier.clearAndSetSemantics { contentDescription = "Map scale, ${bar.endLabel}" }) {
        // Labels are centred over their ticks, so the row is wider than the ruler on both sides.
        Box(Modifier.width(width + 44.dp).height(16.dp)) {
            listOfNotNull("0" to 0f, (bar.middleLabel to 0.5f).takeIf { half }, bar.endLabel to 1f).forEach { (text, at) ->
                Box(Modifier.width(44.dp).align(Alignment.TopStart).offset(x = width * at), contentAlignment = Alignment.Center) { Text(text, style = style, maxLines = 1, softWrap = false) }
            }
        }
        Canvas(Modifier.offset(x = 22.dp).width(width).height(6.dp)) {
            val w = 1.6.dp.toPx()
            val y = size.height - w / 2
            drawLine(Color.White, Offset(0f, y), Offset(size.width, y), w)
            for (x in listOfNotNull(w / 2, (size.width / 2).takeIf { half }, size.width - w / 2)) drawLine(Color.White, Offset(x, 0f), Offset(x, size.height), w)
        }
    }
}

/** Fills the space a live map will take while the map engine starts. */
@Composable
fun MapPlaceholder(modifier: Modifier = Modifier) = Box(modifier.fillMaxSize().background(Palette.MapLand))

/** Who made the map. Its licence asks for this wherever the map is shown. */
@Composable
fun MapCredit(modifier: Modifier = Modifier) = Text(
    "OpenFreeMap © OpenMapTiles  Data from OpenStreetMap", modifier.padding(horizontal = 8.dp, vertical = 3.dp),
    style = AppType.tiny.copy(fontSize = 8.sp, fontWeight = FontWeight.Normal), color = Color(0xB3C4C6CA), maxLines = 1, softWrap = false,
)
