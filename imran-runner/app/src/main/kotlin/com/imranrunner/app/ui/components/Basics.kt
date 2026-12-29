package com.imranrunner.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.IntrinsicMeasurable
import androidx.compose.ui.layout.IntrinsicMeasureScope
import androidx.compose.ui.layout.LayoutModifier
import androidx.compose.ui.layout.Measurable
import androidx.compose.ui.layout.MeasureResult
import androidx.compose.ui.layout.MeasureScope
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape as Shapes
import com.imranrunner.core.model.ActivityType
import kotlin.math.ceil
import kotlin.math.roundToInt

/** Side margin shared by every screen. */
val ScreenPadding = 16.dp

fun Modifier.card(shape: Shape = Shapes.Card, color: Color = Palette.Card, border: Color = Palette.Border): Modifier =
    clip(shape).background(color).border(1.dp, border, shape)

/** Shrinks its content when it is wider than its space, instead of wrapping or cutting it off. */
fun Modifier.shrinkToFit(): Modifier = this.then(ShrinkToFit)

private object ShrinkToFit : LayoutModifier {
    override fun MeasureScope.measure(measurable: Measurable, constraints: Constraints): MeasureResult {
        val placeable = measurable.measure(constraints.copy(minWidth = 0, maxWidth = Constraints.Infinity))
        val scale = scale(placeable.width, constraints.maxWidth)
        val width = (placeable.width * scale).roundToInt().coerceAtLeast(constraints.minWidth)
        return layout(width, (placeable.height * scale).roundToInt()) {
            placeable.placeWithLayer(0, 0) {
                scaleX = scale
                scaleY = scale
                transformOrigin = TransformOrigin(0f, 0f)
            }
        }
    }

    private fun scale(wanted: Int, available: Int): Float = if (available != Constraints.Infinity && wanted > available) available.toFloat() / wanted else 1f

    override fun IntrinsicMeasureScope.minIntrinsicWidth(measurable: IntrinsicMeasurable, height: Int): Int = 0
    override fun IntrinsicMeasureScope.maxIntrinsicWidth(measurable: IntrinsicMeasurable, height: Int): Int = measurable.maxIntrinsicWidth(Constraints.Infinity)
    override fun IntrinsicMeasureScope.minIntrinsicHeight(measurable: IntrinsicMeasurable, width: Int): Int = height(measurable, width)
    override fun IntrinsicMeasureScope.maxIntrinsicHeight(measurable: IntrinsicMeasurable, width: Int): Int = height(measurable, width)

    private fun height(measurable: IntrinsicMeasurable, width: Int): Int =
        ceil(measurable.minIntrinsicHeight(Constraints.Infinity) * scale(measurable.maxIntrinsicWidth(Constraints.Infinity), width)).toInt()
}

val ActivityType.icon: ImageVector
    get() = when (this) {
        ActivityType.RUN -> AppIcons.Runner
        ActivityType.WALK -> AppIcons.Walker
        ActivityType.CYCLE -> AppIcons.Bike
    }

/** A measurement with its smaller unit on the same baseline. */
@Composable
fun Measurement(value: String, unit: String?, size: TextUnit, modifier: Modifier = Modifier, unitSize: TextUnit = size * 0.62f, gap: Dp = 4.dp, color: Color = Palette.Text, ticking: Boolean = false) {
    Row(modifier.shrinkToFit()) {
        Text(value, Modifier.alignByBaseline(), style = AppType.number(size, ticking), color = color, softWrap = false, maxLines = 1)
        if (!unit.isNullOrEmpty()) {
            Text(unit, Modifier.alignByBaseline().padding(start = gap), style = AppType.unit(unitSize), color = color, softWrap = false, maxLines = 1)
        }
    }
}

/** Icon, value and label stacked, as on the live, paused and summary screens. */
@Composable
fun Metric(
    icon: ImageVector?,
    value: String,
    unit: String?,
    label: String,
    modifier: Modifier = Modifier,
    valueSize: TextUnit = 28.sp,
    iconSize: Dp = 24.dp,
    tint: Color = Palette.Text,
    labelLines: Int = 1,
    ticking: Boolean = false,
    spacing: Dp = 5.dp,
) {
    Column(
        modifier.semantics(mergeDescendants = true) {}.padding(horizontal = 4.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(spacing),
    ) {
        if (icon != null) Icon(icon, null, Modifier.size(iconSize), tint = tint)
        Measurement(value, unit, valueSize, ticking = ticking)
        Text(label, style = AppType.label.copy(fontSize = 14.sp), color = Palette.TextSecondary, maxLines = labelLines, overflow = TextOverflow.Ellipsis, textAlign = TextAlign.Center)
    }
}

@Composable
fun VerticalRule(height: Dp, modifier: Modifier = Modifier, color: Color = Color(0xFF4A4A4A)) {
    Box(modifier.width(1.dp).height(height).background(color))
}

@Composable
fun HorizontalRule(modifier: Modifier = Modifier, color: Color = Palette.Divider) {
    Box(modifier.fillMaxWidth().height(1.dp).background(color))
}

@Composable
fun SectionTitle(text: String, modifier: Modifier = Modifier, trailing: @Composable (() -> Unit)? = null) {
    Row(modifier.fillMaxWidth().heightIn(min = 28.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(text, Modifier.weight(1f).semantics { heading() }, style = AppType.section)
        trailing?.invoke()
    }
}

/** The lime badge. The space around it belongs to the button, so it can be hit while walking. */
@Composable
fun PremiumPill(onClick: () -> Unit, modifier: Modifier = Modifier, large: Boolean = false) {
    Box(
        modifier.clip(Shapes.Small).clickable(role = Role.Button, onClickLabel = "See what is included", onClick = onClick).heightIn(min = 44.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        Box(Modifier.clip(Shapes.Pill).background(Palette.Lime).padding(horizontal = if (large) 13.dp else 9.dp, vertical = if (large) 4.dp else 3.dp)) {
            Text("PREMIUM", style = AppType.brand.copy(fontSize = if (large) 15.sp else 13.sp), color = Palette.OnLime)
        }
    }
}

/** The runner, "Imran Runner" and the badge that open most screens. */
@Composable
fun BrandHeader(onPremium: () -> Unit, modifier: Modifier = Modifier, onBack: (() -> Unit)? = null, trailing: @Composable (() -> Unit)? = null) {
    Row(modifier.fillMaxWidth().height(52.dp), verticalAlignment = Alignment.CenterVertically) {
        if (onBack != null) {
            BarIcon(AppIcons.ArrowLeft, "Back", onBack, Modifier.padding(start = 6.dp))
            Spacer(Modifier.width(14.dp))
        } else {
            Spacer(Modifier.width(ScreenPadding + 4.dp))
        }
        Row(Modifier.weight(1f).shrinkToFit(), verticalAlignment = Alignment.CenterVertically) {
            Icon(AppIcons.Runner, null, Modifier.size(27.dp), tint = Palette.Lime)
            Text("Imran Runner", Modifier.padding(start = 6.dp, end = 10.dp), style = AppType.brand, softWrap = false)
            PremiumPill(onPremium)
        }
        if (trailing != null) trailing() else Spacer(Modifier.width(ScreenPadding))
    }
}

/** A 48 dp touch target around a small icon, for bars and rows. */
@Composable
fun BarIcon(icon: ImageVector, description: String, onClick: () -> Unit, modifier: Modifier = Modifier, tint: Color = Palette.Text, size: Dp = 24.dp, enabled: Boolean = true) {
    Box(
        modifier.size(48.dp).clip(CircleShape).clickable(enabled = enabled, role = Role.Button, onClick = onClick).semantics { contentDescription = description },
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, null, Modifier.size(size), tint = if (enabled) tint else Palette.TextDisabled)
    }
}

/** Back arrow, centred title and an optional action, as on the preparation screen. */
@Composable
fun TitleBar(title: String, onBack: () -> Unit, modifier: Modifier = Modifier, action: @Composable (() -> Unit)? = null) {
    Box(modifier.fillMaxWidth().height(56.dp).padding(horizontal = 6.dp)) {
        BarIcon(AppIcons.ArrowLeft, "Back", onBack, Modifier.align(Alignment.CenterStart))
        Text(
            title,
            Modifier.align(Alignment.Center).padding(horizontal = 52.dp).shrinkToFit().semantics { heading() },
            style = AppType.appBar,
            maxLines = 1,
            softWrap = false,
        )
        if (action != null) Box(Modifier.align(Alignment.CenterEnd)) { action() }
    }
}

/** Shown wherever there is nothing recorded yet, instead of invented numbers. */
@Composable
fun EmptyState(icon: ImageVector, title: String, text: String, modifier: Modifier = Modifier, action: @Composable (() -> Unit)? = null) {
    Column(modifier.fillMaxWidth().padding(horizontal = 24.dp, vertical = 28.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(icon, null, Modifier.size(38.dp), tint = Palette.Lime)
        Text(title, Modifier.padding(top = 14.dp), style = AppType.section, textAlign = TextAlign.Center)
        Text(text, Modifier.padding(top = 6.dp), style = AppType.small, color = Palette.TextSecondary, textAlign = TextAlign.Center)
        if (action != null) Box(Modifier.padding(top = 18.dp)) { action() }
    }
}

@Composable
fun Note(icon: ImageVector, text: String, modifier: Modifier = Modifier, tint: Color = Palette.TextSecondary) {
    Row(modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Icon(icon, null, Modifier.padding(top = 1.dp).size(18.dp), tint = tint)
        Text(text, style = AppType.small, color = Palette.TextSecondary)
    }
}
