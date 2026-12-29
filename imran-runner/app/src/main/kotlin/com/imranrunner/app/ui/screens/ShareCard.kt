package com.imranrunner.app.ui.screens

import androidx.compose.runtime.Immutable
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Canvas
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.CanvasDrawScope
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.graphics.painter.Painter
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.sp
import com.imranrunner.app.model.Activity
import com.imranrunner.app.ui.components.ProjectedRoute
import com.imranrunner.app.ui.components.projected
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.format.Formats
import com.imranrunner.core.geo.GeoBounds
import com.imranrunner.core.geo.RouteCamera
import com.imranrunner.core.model.UnitSystem
import kotlin.math.max
import kotlin.math.roundToInt

enum class ShareLook(val label: String) { MAP("Map"), PHOTO("Photo"), PLAIN("Plain") }

@Immutable
class ShareContent(
    val activity: Activity,
    val unit: UnitSystem,
    val look: ShareLook,
    /** A map picture for exactly [ShareCard.camera], when one could be loaded. */
    val map: ImageBitmap? = null,
    val photo: ImageBitmap? = null,
    /** "Fastest 1 km" and the like. */
    val highlight: String? = null,
)

/**
 * The picture for Instagram Stories: 1080 × 1920. The top and bottom 250 pixels carry nothing important,
 * because Instagram puts its own controls there.
 */
object ShareCard {
    const val WIDTH = 1080
    const val HEIGHT = 1920
    private val frame = Rect(60f, 640f, 1020f, 1300f)

    /** The map is rendered at half this size, in density-independent pixels. */
    const val MAP_WIDTH = 480
    const val MAP_HEIGHT = 330

    fun camera(bounds: GeoBounds): RouteCamera = RouteCamera.fit(bounds, MAP_WIDTH.toDouble(), MAP_HEIGHT.toDouble(), 44.0)

    fun draw(content: ShareContent, fonts: FontFamily.Resolver, logo: Painter, runner: Painter): ImageBitmap {
        val image = ImageBitmap(WIDTH, HEIGHT)
        // One sp is one pixel here, whatever font size the phone uses.
        val density = Density(1f, 1f)
        val text = TextMeasurer(fonts, density, LayoutDirection.Ltr)
        CanvasDrawScope().draw(density, LayoutDirection.Ltr, Canvas(image), Size(WIDTH.toFloat(), HEIGHT.toFloat())) { card(content, text, logo, runner) }
        return image
    }

    private fun DrawScope.card(c: ShareContent, text: TextMeasurer, logo: Painter, runner: Painter) {
        val a = c.activity
        val unit = c.unit
        drawRect(Palette.Background)
        if (c.look == ShareLook.PHOTO && c.photo != null) {
            cover(c.photo, Rect(0f, 0f, size.width, size.height))
            drawRect(Brush.verticalGradient(0f to Color(0x99000000), 0.24f to Color(0x26000000), 0.48f to Color(0x26000000), 0.66f to Color(0xB3000000), 1f to Color(0xF2000000)))
        }

        val photo = c.look == ShareLook.PHOTO && c.photo != null
        fun title(style: TextStyle, s: String, x: Float, y: Float, maxWidth: Float, centred: Boolean) {
            val laid = text.measure(s, style, softWrap = false, maxLines = 1)
            val fit = (maxWidth / laid.size.width).coerceAtMost(1f)
            translate(if (centred) x - laid.size.width * fit / 2 else x, y) { scale(fit, fit, Offset.Zero) { drawText(laid) } }
        }
        val name = AppType.screenTitle.copy(fontSize = 58.sp, color = Palette.Text)
        val date = AppType.rowBody.copy(fontSize = 36.sp, color = Color(0xFFC9C9C9))
        val number = text.measure(Formats.distance(a.distanceM, unit), AppType.number(if (photo) 230.sp else 250.sp).copy(color = Palette.Text), softWrap = false, maxLines = 1)
        val label = text.measure(unit.distanceLabel.uppercase(), AppType.unit(84.sp).copy(color = Palette.Lime), softWrap = false, maxLines = 1)
        val left: Float
        val top: Float
        if (photo) {
            // A person usually fills the middle of a photo, so everything keeps to the edges.
            val logoSize = Size(266f, 166f)
            translate(84f, 236f) { with(logo) { draw(logoSize) } }
            title(name, a.title, 90f, 1_190f, 560f, centred = false)
            title(date, Formats.dayAndTime(a.startedAt), 90f, 1_264f, 560f, centred = false)
            route(c, Rect(690f, 1_170f, 1_020f, 1_500f), 9f)
            left = 84f
            top = 1_304f
        } else {
            val logoSize = Size(372f, 232f)
            translate((size.width - logoSize.width) / 2, 232f) { with(logo) { draw(logoSize) } }
            title(name, a.title, size.width / 2, 500f, 900f, centred = true)
            title(date, Formats.dayAndTime(a.startedAt), size.width / 2, 575f, 900f, centred = true)
            route(c, frame, 13f)
            left = (size.width - number.size.width - 22f - label.size.width) / 2
            top = 1_300f
        }
        drawText(number, topLeft = Offset(left, top))
        drawText(label, topLeft = Offset(left + number.size.width + 22f, top + number.firstBaseline - label.firstBaseline))

        val cells = buildList {
            add(Formats.duration(a.movingMs) to "TIME")
            if (a.type.isOnFoot) add("${Formats.pace(a.pace, unit)} ${unit.paceLabel}" to "PACE") else add("${Formats.speed(a.averageSpeedMps, unit)} ${unit.speedLabel}" to "AVG SPEED")
            add("${Formats.calories(a.calories)} kcal" to "CALORIES")
        }
        val cell = 900f / cells.size
        cells.forEachIndexed { i, (value, name) ->
            val centre = 90f + cell * (i + 0.5f)
            val v = text.measure(value, AppType.number(60.sp).copy(color = Palette.Text), softWrap = false, maxLines = 1)
            val n = text.measure(name, AppType.label.copy(fontSize = 31.sp, color = Color(0xFFB4B4B4)), softWrap = false, maxLines = 1)
            val fit = ((cell - 24f) / v.size.width).coerceAtMost(1f)
            translate(centre - v.size.width * fit / 2, 1_560f) { scale(fit, fit, Offset.Zero) { drawText(v) } }
            drawText(n, topLeft = Offset(centre - n.size.width / 2, 1_632f))
            if (i > 0) drawLine(Color(0xFF5A5A5A), Offset(90f + cell * i, 1_568f), Offset(90f + cell * i, 1_662f), 2f)
        }
        c.highlight?.let { h ->
            val laid = text.measure(h.uppercase(), AppType.brand.copy(fontSize = 34.sp, fontWeight = FontWeight.Bold, color = Palette.OnLime), softWrap = false, maxLines = 1)
            val w = laid.size.width + 100f
            val x = (size.width - w) / 2
            drawRoundRect(Palette.Lime, Offset(x, 1_706f), Size(w, 58f), CornerRadius(29f))
            translate(x + 26f, 1_715f) { with(runner) { draw(Size(40f, 40f), colorFilter = androidx.compose.ui.graphics.ColorFilter.tint(Palette.OnLime)) } }
            drawText(laid, topLeft = Offset(x + 74f, 1_706f + (58f - laid.size.height) / 2))
        }
        if (c.look == ShareLook.MAP && c.map != null) {
            val credit = text.measure("© OpenFreeMap © OpenMapTiles © OpenStreetMap", AppType.tiny.copy(fontSize = 17.sp, color = Color(0xFF8E8E8E)), softWrap = false, maxLines = 1)
            drawText(credit, topLeft = Offset(frame.right - credit.size.width - 18f, frame.bottom - credit.size.height - 12f))
        }
    }

    private fun DrawScope.route(c: ShareContent, area: Rect, width: Float) {
        val bounds = c.activity.route.bounds ?: return
        val onMap = c.look == ShareLook.MAP
        if (onMap) {
            val shape = Path().apply { addRoundRect(RoundRect(area, CornerRadius(44f))) }
            clipPath(shape) {
                drawRect(Palette.MapLand, area.topLeft, area.size)
                if (c.map != null) drawImage(c.map, IntOffset.Zero, IntSize(c.map.width, c.map.height), IntOffset(area.left.roundToInt(), area.top.roundToInt()), IntSize(area.width.roundToInt(), area.height.roundToInt()), filterQuality = FilterQuality.High)
            }
            drawPath(shape, Color(0xFF2E2E2E), style = Stroke(2.5f))
        }
        val factor = if (onMap) area.width / MAP_WIDTH else 2f
        val camera = if (onMap) camera(bounds) else RouteCamera.fit(bounds, area.width / 2.0, area.height / 2.0, 12.0)
        drawLine(projected(c.activity.route, camera), area.topLeft, factor, width)
    }

    private fun DrawScope.drawLine(route: ProjectedRoute, origin: Offset, factor: Float, width: Float) {
        val path = Path()
        for (line in route.lines) {
            path.moveTo(origin.x + line[0] * factor, origin.y + line[1] * factor)
            for (i in 2 until line.size step 2) path.lineTo(origin.x + line[i] * factor, origin.y + line[i + 1] * factor)
        }
        drawPath(path, Palette.Lime, style = Stroke(width, cap = StrokeCap.Round, join = StrokeJoin.Round))
        fun at(o: Offset) = Offset(origin.x + o.x * factor, origin.y + o.y * factor)
        route.first?.let { drawCircle(Color.White, width * 1.15f, at(it)); drawCircle(Palette.Background, width * 0.62f, at(it)) }
        route.last?.let { drawCircle(Color.White, width * 1.6f, at(it)); drawCircle(Palette.Lime, width * 1.08f, at(it)) }
    }

    /** Fills [area] with [image], cutting off what does not fit. */
    private fun DrawScope.cover(image: ImageBitmap, area: Rect) {
        val scale = max(area.width / image.width, area.height / image.height)
        val w = (area.width / scale).roundToInt().coerceAtMost(image.width)
        val h = (area.height / scale).roundToInt().coerceAtMost(image.height)
        drawImage(image, IntOffset((image.width - w) / 2, (image.height - h) / 2), IntSize(w, h), IntOffset(area.left.roundToInt(), area.top.roundToInt()), IntSize(area.width.roundToInt(), area.height.roundToInt()), filterQuality = FilterQuality.High)
    }
}
