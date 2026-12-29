package com.imranrunner.app.ui.components

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.MutableTransitionState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.Orientation
import androidx.compose.foundation.gestures.draggable
import androidx.compose.foundation.gestures.rememberDraggableState
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.dismiss
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.paneTitle
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.PlatformBackHandler
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.keyboardInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.roundToInt

/**
 * Sheets, dialogs and messages are drawn in one place above everything else, so they also cover the
 * bottom navigation no matter which screen opened them.
 */
class OverlayState {
    internal class Layer(val content: @Composable () -> Unit)

    internal val layers = mutableStateListOf<Layer>()
    var message by mutableStateOf<Message?>(null)
        private set

    fun show(text: String, action: String? = null, isError: Boolean = false, onAction: () -> Unit = {}) {
        message = Message(text, action, isError, onAction)
    }

    fun clearMessage() {
        message = null
    }

    class Message(val text: String, val action: String?, val isError: Boolean, val onAction: () -> Unit)
}

val LocalOverlay = staticCompositionLocalOf<OverlayState> { error("OverlayHost is missing") }

@Composable
fun OverlayHost(state: OverlayState = remember { OverlayState() }, content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalOverlay provides state) {
        Box(Modifier.fillMaxSize().background(Palette.Background)) {
            // While something is open, screen readers must not wander into the page behind it.
            Box(Modifier.fillMaxSize().then(if (state.layers.isEmpty()) Modifier else Modifier.clearAndSetSemantics {})) { content() }
            state.layers.forEach { layer -> key(layer) { layer.content() } }
            MessageBar(state)
        }
    }
}

@Composable
private fun OverlayLayer(visible: Boolean, content: @Composable (MutableTransitionState<Boolean>) -> Unit) {
    val host = LocalOverlay.current
    val shown = remember { MutableTransitionState(false) }
    shown.targetState = visible
    val latest by rememberUpdatedState(content)
    if (shown.currentState || shown.targetState) {
        DisposableEffect(host) {
            val layer = OverlayState.Layer { latest(shown) }
            host.layers.add(layer)
            onDispose { host.layers.remove(layer) }
        }
    }
}

@Composable
private fun Scrim(shown: MutableTransitionState<Boolean>, onClick: () -> Unit) {
    AnimatedVisibility(shown, enter = fadeIn(tween(180)), exit = fadeOut(tween(180))) {
        Box(Modifier.fillMaxSize().background(Color(0xB3000000)).clickable(remember { MutableInteractionSource() }, null, onClickLabel = "Close", onClick = onClick))
    }
}

/** A bottom sheet that can be dismissed by dragging, tapping outside or going back. */
@Composable
fun AppSheet(visible: Boolean, onDismiss: () -> Unit, title: String, scrollable: Boolean = true, content: @Composable ColumnScope.() -> Unit) {
    OverlayLayer(visible) { shown ->
        PlatformBackHandler(shown.targetState, onDismiss)
        BoxWithConstraints(Modifier.fillMaxSize()) {
            val tallest = maxHeight * 0.88f
            Scrim(shown, onDismiss)
            AnimatedVisibility(
                shown,
                Modifier.align(Alignment.BottomCenter),
                enter = slideInVertically(tween(280, easing = FastOutSlowInEasing)) { it },
                exit = slideOutVertically(tween(220, easing = FastOutSlowInEasing)) { it },
            ) {
                val offset = remember { Animatable(0f) }
                val scope = rememberCoroutineScope()
                val far = with(LocalDensity.current) { 110.dp.toPx() }
                Column(
                    Modifier
                        .offset { IntOffset(0, offset.value.roundToInt()) }
                        .widthIn(max = 560.dp)
                        .fillMaxWidth()
                        .heightIn(max = tallest)
                        .clip(Shape.Sheet)
                        .background(Color(0xFF141414))
                        .border(1.dp, Palette.Border, Shape.Sheet)
                        .semantics {
                            paneTitle = title
                            dismiss { onDismiss(); true }
                        }
                        .clickable(remember { MutableInteractionSource() }, null) {}
                        .keyboardInset()
                        .bottomInset(),
                ) {
                    Column(
                        Modifier.fillMaxWidth().draggable(
                            rememberDraggableState { d -> scope.launch { offset.snapTo((offset.value + d).coerceAtLeast(0f)) } },
                            Orientation.Vertical,
                            onDragStopped = { velocity -> if (offset.value > far || velocity > 1_800) onDismiss() else offset.animateTo(0f, tween(180)) },
                        ),
                        horizontalAlignment = Alignment.CenterHorizontally,
                    ) {
                        Box(Modifier.padding(top = 10.dp).size(width = 38.dp, height = 4.dp).clip(Shape.Pill).background(Palette.Outline))
                        Row(Modifier.fillMaxWidth().padding(start = 20.dp, end = 8.dp, top = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                            Text(title, Modifier.weight(1f).semantics { heading() }, style = AppType.section)
                            BarIcon(AppIcons.Close, "Close", onDismiss, tint = Palette.TextSecondary, size = 20.dp)
                        }
                    }
                    Column(
                        Modifier
                            .fillMaxWidth()
                            .then(if (scrollable) Modifier.verticalScroll(rememberScrollState()) else Modifier)
                            .padding(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 20.dp),
                        content = content,
                    )
                }
            }
        }
    }
}

/** Asks before something that cannot be undone. */
@Composable
fun ConfirmDialog(
    visible: Boolean,
    title: String,
    text: String,
    confirm: String,
    onConfirm: () -> Unit,
    onDismiss: () -> Unit,
    dismiss: String = "CANCEL",
    danger: Boolean = false,
    icon: ImageVector? = null,
    extra: @Composable (ColumnScope.() -> Unit)? = null,
    confirmEnabled: Boolean = true,
) {
    OverlayLayer(visible) { shown ->
        PlatformBackHandler(shown.targetState, onDismiss)
        Box(Modifier.fillMaxSize().keyboardInset(), contentAlignment = Alignment.Center) {
            Scrim(shown, onDismiss)
            AnimatedVisibility(shown, enter = fadeIn(tween(160)) + scaleIn(tween(200, easing = FastOutSlowInEasing), 0.94f), exit = fadeOut(tween(140))) {
                Column(
                    Modifier
                        .padding(24.dp)
                        .widthIn(max = 420.dp)
                        .fillMaxWidth()
                        .card(Shape.Card, Color(0xFF161616))
                        .semantics { paneTitle = title }
                        .clickable(remember { MutableInteractionSource() }, null) {}
                        .padding(20.dp),
                ) {
                    if (icon != null) Icon(icon, null, Modifier.padding(bottom = 12.dp).size(30.dp), tint = if (danger) Palette.Danger else Palette.Lime)
                    Text(title, Modifier.semantics { heading() }, style = AppType.section)
                    Text(text, Modifier.padding(top = 8.dp), style = AppType.body.copy(fontSize = AppType.small.fontSize * 1.08f), color = Palette.TextSecondary)
                    extra?.invoke(this)
                    ButtonPair(
                        { m -> GreyButton(dismiss, onDismiss, m, minHeight = 50.dp) },
                        { m ->
                            BigButton(
                                confirm, onConfirm, m, minHeight = 50.dp, enabled = confirmEnabled,
                                color = if (danger) Palette.Danger else Palette.Lime,
                            )
                        },
                        Modifier.padding(top = 20.dp),
                    )
                }
            }
        }
    }
}

@Composable
private fun MessageBar(state: OverlayState) {
    val message = state.message
    var last by remember { mutableStateOf<OverlayState.Message?>(null) }
    if (message != null) last = message
    LaunchedEffect(message) {
        if (message != null) {
            delay(if (message.action != null) 6_000 else 3_200)
            if (state.message === message) state.clearMessage()
        }
    }
    Box(Modifier.fillMaxSize().bottomInset().keyboardInset().padding(start = 14.dp, end = 14.dp, bottom = 74.dp), contentAlignment = Alignment.BottomCenter) {
        AnimatedVisibility(message != null, enter = fadeIn(tween(160)) + slideInVertically(tween(220)) { it / 2 }, exit = fadeOut(tween(160))) {
            val shown = last ?: return@AnimatedVisibility
            Row(
                Modifier.widthIn(max = 520.dp).fillMaxWidth().card(Shape.Field, Color(0xFF242424), Color(0xFF3A3A3A)).semantics { liveRegion = LiveRegionMode.Polite }.padding(start = 14.dp, end = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Icon(if (shown.isError) AppIcons.Warning else AppIcons.Check, null, Modifier.size(18.dp), tint = if (shown.isError) Palette.Warning else Palette.Lime)
                Text(shown.text, Modifier.weight(1f).padding(vertical = 14.dp), style = AppType.small.copy(color = Palette.Text))
                if (shown.action != null) {
                    TextAction(shown.action, { state.clearMessage(); shown.onAction() })
                } else {
                    Box(Modifier.width(6.dp).height(1.dp))
                }
            }
        }
    }
}
