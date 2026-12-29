package com.imranrunner.app.ui.components

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.platform.reducedMotion
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.UnitSystem
import kotlinx.coroutines.delay
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow

private val WeekDays = listOf("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
private val WeekDaysSpoken = listOf("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

/** The seven lime columns of the home card. They grow in, and a tapped day tells its distance. */
@Composable
fun WeekBars(metersPerDay: List<Double>, unit: UnitSystem, modifier: Modifier = Modifier, barWidth: Dp = 14.dp, tallest: Dp = 64.dp) {
    val top = max(metersPerDay.maxOrNull() ?: 0.0, 1.0)
    val still = reducedMotion()
    var chosen by remember { mutableStateOf<Int?>(null) }
    val spoken = metersPerDay.mapIndexed { i, m -> "${WeekDaysSpoken[i]} ${Formats.distance(m, unit)}" }.joinToString(", ")
    Row(modifier.clearAndSetSemantics { contentDescription = "Distance per day in ${unit.spokenPlural}: $spoken" }) {
        metersPerDay.forEachIndexed { i, meters ->
            val grown = remember { Animatable(0f) }
            LaunchedEffect(meters, top) {
                val target = (meters / top).toFloat()
                if (still) {
                    grown.snapTo(target)
                } else {
                    delay(i * 45L)
                    grown.animateTo(target, tween(560, easing = FastOutSlowInEasing))
                }
            }
            Column(
                Modifier.weight(1f).clickable(remember { MutableInteractionSource() }, null) { chosen = if (chosen == i) null else i },
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text(
                    if (chosen == i) Formats.distance(meters, unit, 1) else "",
                    Modifier.height(15.dp).shrinkToFit(),
                    style = AppType.rowTitle.copy(fontSize = 12.sp),
                    maxLines = 1,
                    softWrap = false,
                )
                Box(Modifier.height(tallest), contentAlignment = Alignment.BottomCenter) {
                    val height = if (meters > 0) max(3f, tallest.value * grown.value).dp else 2.dp
                    Box(
                        Modifier.width(barWidth).height(height).clip(RoundedCornerShape(topStart = 3.dp, topEnd = 3.dp))
                            .background(if (meters <= 0) Color(0xFF3C3C3C) else if (chosen == null || chosen == i) Palette.Lime else Palette.Lime.copy(alpha = 0.45f)),
                    )
                }
                Text(WeekDays[i], Modifier.padding(top = 7.dp).shrinkToFit(), style = AppType.tiny.copy(fontSize = 9.2.sp), maxLines = 1, softWrap = false)
            }
        }
    }
}

/** Progress towards a goal. */
@Composable
fun GoalBar(progress: Double, modifier: Modifier = Modifier, height: Dp = 11.dp) {
    val still = reducedMotion()
    val shown = remember { Animatable(0f) }
    LaunchedEffect(progress) {
        val target = progress.coerceIn(0.0, 1.0).toFloat()
        if (still) shown.snapTo(target) else shown.animateTo(target, tween(700, easing = FastOutSlowInEasing))
    }
    Box(modifier.fillMaxWidth().height(height).clip(Shape.Pill).background(Palette.Track).semantics { contentDescription = "${(progress * 100).toInt()} percent" }) {
        Box(Modifier.fillMaxHeight().fillMaxWidth(shown.value).clip(Shape.Pill).background(Palette.Lime))
    }
}

/** Distances per day or month with a readable scale; tap or drag to read one column. */
@Composable
fun BarChart(
    values: List<Double>,
    xLabel: (Int) -> String?,
    readout: (Int) -> String,
    formatY: (Double) -> String,
    description: String,
    modifier: Modifier = Modifier,
    height: Dp = 150.dp,
    /** How much of [values] makes one displayed unit, so grid lines fall on whole kilometres or miles. */
    unitSize: Double = 1.0,
) {
    val measurer = rememberTextMeasurer()
    val still = reducedMotion()
    val grown = remember { Animatable(if (still) 1f else 0f) }
    var chosen by remember(values) { mutableStateOf<Int?>(null) }
    LaunchedEffect(values) {
        if (!still) {
            grown.snapTo(0f)
            grown.animateTo(1f, tween(480, easing = FastOutSlowInEasing))
        }
    }
    val scale = remember(values, unitSize) { Scale.of(0.0, max((values.maxOrNull() ?: 0.0) / unitSize, 1.0), false, 3).times(unitSize) }
    fun hit(x: Float, width: Float, gutter: Float): Int? {
        if (values.isEmpty() || width <= gutter) return null
        return ((x - gutter) / (width - gutter) * values.size).toInt().coerceIn(0, values.lastIndex)
    }
    Canvas(
        modifier
            .fillMaxWidth()
            .height(height)
            .pointerInput(values) { detectTapGestures { p -> val i = hit(p.x, size.width.toFloat(), 34.dp.toPx()); chosen = if (i == chosen) null else i } }
            .pointerInput(values) { detectHorizontalDragGestures { change, _ -> chosen = hit(change.position.x, size.width.toFloat(), 34.dp.toPx()) } }
            .semantics { contentDescription = description },
    ) {
        val gutter = 34.dp.toPx()
        val top = 24.dp.toPx()
        val bottom = size.height - 20.dp.toPx()
        fun y(v: Double) = bottom - ((v - scale.low) / (scale.high - scale.low)).toFloat() * (bottom - top)
        scale.ticks.forEach { t ->
            drawLine(GridColor, Offset(gutter, y(t)), Offset(size.width, y(t)), 1.dp.toPx())
            label(measurer, formatY(t), Offset(gutter - 7.dp.toPx(), y(t)), 1f, 0.5f)
        }
        val slot = (size.width - gutter) / values.size.coerceAtLeast(1)
        val bar = min(slot - 2.dp.toPx(), 20.dp.toPx()).coerceAtLeast(2.dp.toPx())
        values.forEachIndexed { i, v ->
            val cx = gutter + slot * (i + 0.5f)
            if (v > 0) {
                val h = max((bottom - y(v)) * grown.value, 2.dp.toPx())
                val r = CornerRadius(min(bar / 2, 4.dp.toPx()))
                drawPath(
                    Path().apply { addRoundRect(RoundRect(Rect(Offset(cx - bar / 2, bottom - h), Size(bar, h)), topLeft = r, topRight = r)) },
                    if (chosen == null || chosen == i) Palette.Lime else Palette.Lime.copy(alpha = 0.4f),
                )
            }
            xLabel(i)?.let { label(measurer, it, Offset(cx, bottom + 6.dp.toPx()), 0.5f, 0f) }
        }
        chosen?.let { i -> bubble(measurer, readout(i), gutter + slot * (i + 0.5f), gutter) }
    }
}

/** Round axis values that enclose the data. */
class Scale(val low: Double, val high: Double, val ticks: List<Double>) {
    fun times(factor: Double) = Scale(low * factor, high * factor, ticks.map { it * factor })

    companion object {
        private val timeSteps = doubleArrayOf(5.0, 10.0, 15.0, 20.0, 30.0, 60.0, 120.0, 300.0, 600.0)

        /** With [time] the values are seconds, so steps are ones people read as minutes. */
        fun of(low: Double, high: Double, time: Boolean, intervals: Int = 3): Scale {
            val span = max(high - low, 1e-6)
            val rough = span / intervals
            val step = if (time) {
                timeSteps.firstOrNull { it >= rough } ?: (ceil(rough / 600) * 600)
            } else {
                val magnitude = 10.0.pow(floor(log10(rough)))
                listOf(1.0, 2.0, 2.5, 5.0, 10.0).first { it * magnitude >= rough * 0.999 } * magnitude
            }
            val from = floor(low / step + 1e-9) * step
            val to = max(ceil(high / step - 1e-9) * step, from + step)
            return Scale(from, to, generateSequence(from) { it + step }.takeWhile { it <= to + step * 1e-6 }.toList())
        }
    }
}

data class GraphPoint(val x: Double, val y: Double)

/**
 * One measurement along the run. A finger on the graph reads off the exact spot.
 *
 * With [inverted] smaller is higher, which is how runners read pace.
 */
@Composable
fun LineGraph(
    points: List<GraphPoint>,
    /** How much of x makes one displayed unit; the axis marks round numbers of it. */
    xUnit: Double,
    formatY: (Double) -> String,
    readout: (GraphPoint) -> String,
    description: String,
    modifier: Modifier = Modifier,
    inverted: Boolean = false,
    time: Boolean = false,
    minimumSpan: Double = 0.0,
    average: Double? = null,
    height: Dp = 168.dp,
) {
    if (points.size < 2) return
    val measurer = rememberTextMeasurer()
    val still = reducedMotion()
    val drawn = remember { Animatable(if (still) 1f else 0f) }
    LaunchedEffect(Unit) { drawn.animateTo(1f, tween(800, easing = FastOutSlowInEasing)) }
    var touch by remember(points) { mutableStateOf<Float?>(null) }
    val scale = remember(points, minimumSpan) {
        val sorted = points.map { it.y }.sorted()
        // A single stop for a shoelace must not flatten the rest of the graph.
        var low = sorted[(sorted.size * 0.01).toInt()]
        var high = sorted[(sorted.size * 0.985).toInt().coerceAtMost(sorted.lastIndex)]
        if (high - low < minimumSpan) {
            val mid = (low + high) / 2
            low = mid - minimumSpan / 2
            high = mid + minimumSpan / 2
        }
        Scale.of(max(low, 0.0), high, time)
    }
    Canvas(
        modifier
            .fillMaxWidth()
            .height(height)
            .pointerInput(points) { detectTapGestures(onPress = { p -> touch = p.x; tryAwaitRelease() }, onDoubleTap = { touch = null }) }
            .pointerInput(points) { detectHorizontalDragGestures { change, _ -> touch = change.position.x } }
            .semantics { contentDescription = description },
    ) {
        val style = AxisStyle
        val gutter = scale.ticks.maxOf { measurer.measure(formatY(it), style).size.width } + 9.dp.toPx()
        val top = 26.dp.toPx()
        val bottom = size.height - 21.dp.toPx()
        val right = size.width - 5.dp.toPx()
        val x0 = points.first().x
        val x1 = max(points.last().x, x0 + 1e-6)
        fun px(x: Double) = gutter + ((x - x0) / (x1 - x0)).toFloat() * (right - gutter)
        fun py(v: Double): Float {
            val f = ((v.coerceIn(scale.low, scale.high) - scale.low) / (scale.high - scale.low)).toFloat()
            return if (inverted) top + f * (bottom - top) else bottom - f * (bottom - top)
        }
        scale.ticks.forEach { t ->
            drawLine(GridColor, Offset(gutter, py(t)), Offset(right, py(t)), 1.dp.toPx())
            label(measurer, formatY(t), Offset(gutter - 7.dp.toPx(), py(t)), 1f, 0.5f)
        }
        val along = Scale.of(0.0, (x1 - x0) / xUnit, false, 5)
        along.ticks.filter { it * xUnit <= (x1 - x0) * 1.004 }.forEach { t ->
            label(measurer, plain(t), Offset(px(min(x0 + t * xUnit, x1)), bottom + 7.dp.toPx()), if (t == 0.0) 0f else 0.5f, 0f)
        }

        val line = Path()
        points.forEachIndexed { i, p -> if (i == 0) line.moveTo(px(p.x), py(p.y)) else line.lineTo(px(p.x), py(p.y)) }
        val area = Path().apply {
            addPath(line)
            lineTo(right, bottom)
            lineTo(gutter, bottom)
            close()
        }
        clipRect(right = gutter + (right - gutter) * drawn.value + 4.dp.toPx()) {
            drawPath(area, Palette.Lime.copy(alpha = 0.10f))
            drawPath(line, Palette.Lime, style = Stroke(2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
        }
        if (average != null && average in scale.low..scale.high) {
            drawLine(Palette.TextSecondary, Offset(gutter, py(average)), Offset(right, py(average)), 1.5.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(6.dp.toPx(), 4.dp.toPx())))
        }
        touch?.let { tx ->
            val nearest = points.minBy { abs(px(it.x) - tx) }
            val at = Offset(px(nearest.x), py(nearest.y))
            drawLine(Palette.Text.copy(alpha = 0.55f), Offset(at.x, top - 2.dp.toPx()), Offset(at.x, bottom), 1.dp.toPx())
            drawCircle(Palette.Card, 7.dp.toPx(), at)
            drawCircle(Palette.Lime, 5.dp.toPx(), at)
            bubble(measurer, readout(nearest), at.x, gutter)
        }
    }
}

private val GridColor = Color(0xFF2C2C2C)

private fun plain(v: Double): String = if (abs(v - Math.round(v)) < 1e-6) Math.round(v).toString() else String.format(java.util.Locale.US, "%.2f", v).trimEnd('0')

private val AxisStyle: TextStyle get() = AppType.tiny.copy(fontSize = 10.sp, color = Palette.TextSecondary, fontFeatureSettings = "tnum")

/** [ax] and [ay] say which point of the text sits at [at]: 0 is its start, 1 its end. */
private fun DrawScope.label(measurer: TextMeasurer, text: String, at: Offset, ax: Float, ay: Float) {
    val laid = measurer.measure(text, AxisStyle)
    drawText(laid, topLeft = Offset((at.x - laid.size.width * ax).coerceIn(0f, max(0f, size.width - laid.size.width)), at.y - laid.size.height * ay))
}

private fun DrawScope.bubble(measurer: TextMeasurer, text: String, x: Float, minX: Float) {
    val laid = measurer.measure(text, AppType.rowTitle.copy(fontSize = 13.sp, color = Palette.Text))
    val padding = 8.dp.toPx()
    val w = laid.size.width + padding * 2
    val h = 21.dp.toPx()
    val left = (x - w / 2).coerceIn(min(minX, max(0f, size.width - w)), max(0f, size.width - w))
    drawRoundRect(Color(0xFF303030), Offset(left, 0f), Size(w, h), CornerRadius(6.dp.toPx()))
    drawText(laid, topLeft = Offset(left + padding, (h - laid.size.height) / 2))
}

/** Share of time per heart-rate zone or similar: a thin labelled bar per row. */
@Composable
fun ShareRow(name: String, detail: String, share: Float, modifier: Modifier = Modifier, strength: Float = 1f) {
    Column(modifier.fillMaxWidth().semantics(mergeDescendants = true) {}) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(name, Modifier.weight(1f), style = AppType.rowBody)
            Text(detail, style = AppType.rowBody, color = Palette.TextSecondary)
        }
        Box(Modifier.padding(top = 5.dp).fillMaxWidth().height(7.dp).clip(Shape.Pill).background(Color(0xFF2A2A2A))) {
            Box(Modifier.fillMaxHeight().fillMaxWidth(share.coerceIn(0f, 1f)).clip(Shape.Pill).background(Palette.Lime.copy(alpha = 0.35f + 0.65f * strength)))
        }
    }
}
