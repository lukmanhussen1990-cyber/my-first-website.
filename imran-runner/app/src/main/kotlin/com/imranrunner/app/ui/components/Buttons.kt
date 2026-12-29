package com.imranrunner.app.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.composed
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape as Shapes

/** The three button letterings of the design. */
enum class ButtonLook(internal val style: TextStyle) {
    /** GET STARTED, START RUN */
    SANS(AppType.caps.copy(fontSize = 18.sp, fontWeight = FontWeight.Bold)),

    /** START, PAUSE */
    UPRIGHT(AppType.button),

    /** RESUME, FINISH, SAVE RUN */
    ITALIC(AppType.buttonItalic),
}

/** Sinks slightly while pressed. */
private fun Modifier.pressScale(source: MutableInteractionSource): Modifier = composed {
    val pressed by source.collectIsPressedAsState()
    val scale by animateFloatAsState(if (pressed) 0.97f else 1f, tween(110))
    graphicsLayer {
        scaleX = scale
        scaleY = scale
    }
}

@Composable
fun BigButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: ImageVector? = null,
    iconSize: Dp = 20.dp,
    look: ButtonLook = ButtonLook.UPRIGHT,
    shape: Shape = Shapes.Button,
    minHeight: Dp = 56.dp,
    color: Color = Palette.Lime,
    contentColor: Color = Palette.OnLime,
    enabled: Boolean = true,
    busy: Boolean = false,
) {
    val source = remember { MutableInteractionSource() }
    val background = if (enabled) color else Palette.Button
    val foreground = if (enabled) contentColor else Palette.TextDisabled
    Box(
        modifier
            .pressScale(source)
            .heightIn(min = minHeight)
            .clip(shape)
            .background(background)
            .clickable(source, indication = androidx.compose.foundation.LocalIndication.current, enabled = enabled && !busy, role = Role.Button, onClick = onClick)
            .semantics { if (busy) stateDescription = "Working" }
            .padding(horizontal = 20.dp, vertical = 10.dp),
        contentAlignment = Alignment.Center,
    ) {
        if (busy) {
            CircularProgressIndicator(Modifier.size(24.dp), color = foreground, strokeWidth = 2.5.dp)
        } else {
            Row(Modifier.shrinkToFit(), verticalAlignment = Alignment.CenterVertically) {
                if (icon != null) {
                    Icon(icon, null, Modifier.size(iconSize), tint = foreground)
                    Spacer(Modifier.width(12.dp))
                }
                Text(text, style = look.style, color = foreground, softWrap = false, maxLines = 1)
            }
        }
    }
}

@Composable
fun GreyButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, icon: ImageVector? = null, look: ButtonLook = ButtonLook.UPRIGHT, minHeight: Dp = 56.dp, enabled: Boolean = true, busy: Boolean = false, contentColor: Color = Palette.Text) =
    BigButton(text, onClick, modifier, icon, look = look, minHeight = minHeight, color = Palette.Button, contentColor = contentColor, enabled = enabled, busy = busy)

/** A quiet lime text action such as SEE ALL. */
@Composable
fun TextAction(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, color: Color = Palette.Lime, style: TextStyle = AppType.caps, trailing: ImageVector? = null) {
    Row(
        modifier.clip(Shapes.Small).clickable(role = Role.Button, onClick = onClick).heightIn(min = 44.dp).padding(horizontal = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(text, style = style, color = color)
        if (trailing != null) Icon(trailing, null, Modifier.padding(start = 4.dp).size(18.dp), tint = color)
    }
}

/** The outlined round buttons beside START and PAUSE, and on the map. */
@Composable
fun CircleButton(
    icon: ImageVector,
    description: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    size: Dp = 52.dp,
    iconSize: Dp = size * 0.44f,
    color: Color = Color(0xFF131313),
    border: Color = Palette.Outline,
    tint: Color = Palette.Text,
    enabled: Boolean = true,
) {
    val source = remember { MutableInteractionSource() }
    Box(
        modifier
            .size(size)
            .pressScale(source)
            .clip(CircleShape)
            .background(color)
            .border(1.dp, border, CircleShape)
            .clickable(source, indication = androidx.compose.foundation.LocalIndication.current, enabled = enabled, role = Role.Button, onClick = onClick)
            .semantics { contentDescription = description },
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, null, Modifier.size(iconSize), tint = if (enabled) tint else Palette.TextDisabled)
    }
}

/** The big round START. */
@Composable
fun StartCircle(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, diameter: Dp = 104.dp, enabled: Boolean = true) {
    val source = remember { MutableInteractionSource() }
    Box(
        modifier
            .size(diameter)
            .pressScale(source)
            .clip(CircleShape)
            .background(if (enabled) Palette.Lime else Palette.Button)
            .clickable(source, indication = androidx.compose.foundation.LocalIndication.current, enabled = enabled, role = Role.Button, onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Text(text, style = AppType.button.copy(fontSize = (diameter.value * 0.285f).sp), color = if (enabled) Palette.OnLime else Palette.TextDisabled, softWrap = false)
    }
}

@Composable
fun WithContentColor(color: Color, content: @Composable () -> Unit) = CompositionLocalProvider(LocalContentColor provides color, content = content)

/** Two equal buttons side by side; used at the bottom of sheets. */
@Composable
fun ButtonPair(first: @Composable (Modifier) -> Unit, second: @Composable (Modifier) -> Unit, modifier: Modifier = Modifier) {
    Row(modifier.fillMaxWidth()) {
        first(Modifier.weight(1f))
        Spacer(Modifier.width(12.dp))
        second(Modifier.weight(1f))
    }
}
