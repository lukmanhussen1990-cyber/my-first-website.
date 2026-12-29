package com.imranrunner.app.ui.components

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.snapping.rememberSnapFlingBehavior
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.ProgressBarRangeInfo
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.progressBarRangeInfo
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.setProgress
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.filter
import kotlinx.coroutines.launch
import kotlin.math.abs

/** The lime pill switch of the profile screen. The row around it carries the touch target. */
@Composable
fun AppSwitch(checked: Boolean, modifier: Modifier = Modifier, enabled: Boolean = true) {
    val track by animateColorAsState(if (checked) Palette.Lime else Color(0xFF3A3A3A), tween(160))
    val thumb by animateColorAsState(if (checked) Palette.OnLime else Color(0xFFB8B8B8), tween(160))
    val x by animateDpAsState(if (checked) 21.dp else 3.dp, tween(180))
    Box(modifier.size(width = 42.dp, height = 24.dp).alpha(if (enabled) 1f else 0.4f).clip(CircleShape).background(track)) {
        Box(Modifier.offset { androidx.compose.ui.unit.IntOffset(x.roundToPx(), 3.dp.roundToPx()) }.size(18.dp).clip(CircleShape).background(thumb))
    }
}

/** Icon, title and explanation, with whatever belongs on the right. */
@Composable
fun SettingRow(
    title: String,
    modifier: Modifier = Modifier,
    body: String? = null,
    icon: ImageVector? = null,
    tint: Color = Palette.Text,
    titleColor: Color = Palette.Text,
    bodyLines: Int = 3,
    trailing: @Composable (() -> Unit)? = null,
) {
    Row(modifier.fillMaxWidth().heightIn(min = 60.dp).padding(horizontal = 16.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        if (icon != null) Icon(icon, null, Modifier.padding(end = 18.dp).size(24.dp), tint = tint)
        Column(Modifier.weight(1f)) {
            Text(title, style = AppType.rowTitle, color = titleColor)
            if (body != null) Text(body, Modifier.padding(top = 1.dp), style = AppType.rowBody, color = Palette.TextSecondary, maxLines = bodyLines, overflow = TextOverflow.Ellipsis)
        }
        if (trailing != null) Box(Modifier.padding(start = 12.dp)) { trailing() }
    }
}

@Composable
fun LinkRow(title: String, onClick: () -> Unit, modifier: Modifier = Modifier, body: String? = null, icon: ImageVector? = null, value: String? = null, tint: Color = Palette.Text, titleColor: Color = Palette.Text, enabled: Boolean = true, bodyLines: Int = 3) {
    SettingRow(title, modifier.alpha(if (enabled) 1f else 0.45f).clickable(enabled = enabled, role = Role.Button, onClick = onClick), body, icon, tint, titleColor, bodyLines) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (value != null) Text(value, Modifier.padding(end = 6.dp), style = AppType.rowBody, color = Palette.TextSecondary)
            Icon(AppIcons.ChevronRight, null, Modifier.size(22.dp), tint = Palette.Text)
        }
    }
}

@Composable
fun ToggleRow(title: String, checked: Boolean, onChange: (Boolean) -> Unit, modifier: Modifier = Modifier, body: String? = null, icon: ImageVector? = null, enabled: Boolean = true, tint: Color = Palette.Text) {
    SettingRow(title, modifier.toggleable(checked, enabled = enabled, role = Role.Switch, onValueChange = onChange).alpha(if (enabled) 1f else 0.45f), body, icon, tint) {
        AppSwitch(checked)
    }
}

/** One option of a list where exactly one is chosen. */
@Composable
fun ChoiceRow(title: String, selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier, body: String? = null, icon: ImageVector? = null) {
    SettingRow(title, modifier.selectable(selected, role = Role.RadioButton, onClick = onClick), body, icon, tint = if (selected) Palette.Lime else Palette.Text) { RadioMark(selected) }
}

@Composable
fun RadioMark(selected: Boolean, modifier: Modifier = Modifier) {
    val fill by animateColorAsState(if (selected) Palette.Lime else Color.Transparent, tween(140))
    Box(modifier.size(24.dp).clip(CircleShape).background(fill).border(1.5.dp, if (selected) Palette.Lime else Palette.Outline, CircleShape), contentAlignment = Alignment.Center) {
        if (selected) Icon(AppIcons.Check, null, Modifier.size(15.dp), tint = Palette.OnLime)
    }
}

/** A selectable card, for onboarding and sheets. */
@Composable
fun ChoiceCard(title: String, selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier, body: String? = null, icon: ImageVector? = null, multiple: Boolean = false) {
    val border by animateColorAsState(if (selected) Palette.Lime else Palette.Border, tween(140))
    Row(
        modifier
            .fillMaxWidth()
            .heightIn(min = 60.dp)
            .card(Shape.Card, if (selected) Color(0xFF1D2112) else Palette.Card, border)
            .then(
                if (multiple) Modifier.toggleable(selected, role = Role.Checkbox) { onClick() }
                else Modifier.selectable(selected, role = Role.RadioButton, onClick = onClick),
            )
            .padding(horizontal = 16.dp, vertical = 11.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icon != null) Icon(icon, null, Modifier.padding(end = 14.dp).size(24.dp), tint = if (selected) Palette.Lime else Palette.Text)
        Column(Modifier.weight(1f)) {
            Text(title, style = AppType.rowTitle)
            if (body != null) Text(body, style = AppType.rowBody.copy(fontSize = 15.sp), color = Palette.TextSecondary)
        }
        RadioMark(selected, Modifier.padding(start = 12.dp))
    }
}

/** A row of short options, one of which is lit. */
@Composable
fun <T> Segmented(options: List<T>, selected: T, onSelect: (T) -> Unit, label: (T) -> String, modifier: Modifier = Modifier) {
    Row(modifier.fillMaxWidth().height(46.dp).card(Shape.Field, Color(0xFF101010)).padding(3.dp)) {
        options.forEach { option ->
            val isOn = option == selected
            val background by animateColorAsState(if (isOn) Palette.Lime else Color.Transparent, tween(150))
            Box(
                Modifier.weight(1f).fillMaxHeight().clip(Shape.Small).background(background).selectable(isOn, role = Role.Tab, onClick = { onSelect(option) }),
                contentAlignment = Alignment.Center,
            ) {
                Text(label(option), Modifier.shrinkToFit(), style = AppType.rowTitle.copy(fontSize = 17.sp), color = if (isOn) Palette.OnLime else Palette.Text, maxLines = 1, softWrap = false)
            }
        }
    }
}

@Composable
fun Chip(text: String, selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier, icon: ImageVector? = null, compact: Boolean = false) {
    Row(
        modifier
            .heightIn(min = 40.dp)
            .clip(Shape.Pill)
            .background(if (selected) Palette.Lime else Palette.Card)
            .border(1.dp, if (selected) Palette.Lime else Palette.Border, Shape.Pill)
            .selectable(selected, role = Role.Checkbox, onClick = onClick)
            .padding(horizontal = if (compact) 2.dp else 15.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        val color = if (selected) Palette.OnLime else Palette.Text
        if (icon != null) Icon(icon, null, Modifier.padding(end = 7.dp).size(17.dp), tint = color)
        Text(text, style = AppType.rowTitle.copy(fontSize = 16.sp), color = color, maxLines = 1)
    }
}

@Composable
fun AppTextField(
    value: String,
    onChange: (String) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    placeholder: String = "",
    singleLine: Boolean = true,
    minLines: Int = 1,
    maxLength: Int = 60,
    error: String? = null,
    keyboard: KeyboardOptions = KeyboardOptions.Default,
    actions: KeyboardActions = KeyboardActions.Default,
    leading: ImageVector? = null,
    trailing: @Composable (() -> Unit)? = null,
    large: Boolean = false,
) {
    var focused by remember { mutableStateOf(false) }
    val style = if (large) AppType.section.copy(color = Palette.Text) else AppType.bodyStrong.copy(color = Palette.Text)
    Column(modifier.fillMaxWidth()) {
        BasicTextField(
            value,
            { onChange(it.take(maxLength)) },
            Modifier.fillMaxWidth().onFocusChanged { focused = it.isFocused }.semantics { contentDescription = label },
            textStyle = style,
            singleLine = singleLine,
            minLines = minLines,
            maxLines = if (singleLine) 1 else 8,
            cursorBrush = SolidColor(Palette.Lime),
            keyboardOptions = keyboard,
            keyboardActions = actions,
            decorationBox = { field ->
                Row(
                    Modifier.fillMaxWidth().heightIn(min = 54.dp).card(Shape.Field, Palette.Card, if (error != null) Palette.Danger else if (focused) Palette.Lime else Palette.Border).padding(start = 16.dp, end = if (trailing != null) 4.dp else 16.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    if (leading != null) Icon(leading, null, Modifier.padding(end = 12.dp).size(20.dp), tint = Palette.TextSecondary)
                    Box(Modifier.weight(1f).padding(vertical = 14.dp)) {
                        if (value.isEmpty()) Text(placeholder.ifEmpty { label }, style = style, color = Palette.TextDisabled)
                        field()
                    }
                    trailing?.invoke()
                }
            },
        )
        if (error != null) Text(error, Modifier.padding(start = 4.dp, top = 6.dp), style = AppType.small, color = Palette.Danger)
    }
}

/** A snapping wheel, faster than a keyboard for age, height and weight. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun WheelPicker(
    count: Int,
    selected: Int,
    onSelected: (Int) -> Unit,
    label: (Int) -> String,
    description: String,
    modifier: Modifier = Modifier,
    rowHeight: Dp = 46.dp,
    visibleRows: Int = 5,
) {
    val state = rememberLazyListState(selected.coerceIn(0, count - 1))
    val scope = rememberCoroutineScope()
    val report by rememberUpdatedState(onSelected)
    val centre by remember { derivedStateOf { state.firstVisibleItemIndex + if (state.firstVisibleItemScrollOffset > (state.layoutInfo.visibleItemsInfo.firstOrNull()?.size ?: 1) / 2) 1 else 0 } }
    LaunchedEffect(state) {
        // Only a settled wheel is a choice.
        snapshotFlow { state.isScrollInProgress to centre }.filter { !it.first }.distinctUntilChanged().collect { report(it.second.coerceIn(0, count - 1)) }
    }
    LaunchedEffect(selected, count) { if (!state.isScrollInProgress && centre != selected) state.scrollToItem(selected.coerceIn(0, count - 1)) }
    Box(
        modifier.height(rowHeight * visibleRows).clearAndSetSemantics {
            contentDescription = description
            stateDescription = label(centre.coerceIn(0, count - 1))
            progressBarRangeInfo = ProgressBarRangeInfo(centre.toFloat(), 0f..(count - 1).toFloat(), count - 2)
            setProgress { target -> scope.launch { state.scrollToItem(target.toInt().coerceIn(0, count - 1)) }; true }
        },
        contentAlignment = Alignment.Center,
    ) {
        Box(Modifier.fillMaxWidth().height(rowHeight).clip(Shape.Small).background(Color(0xFF242424)))
        LazyColumn(
            Modifier.fillMaxWidth().fillMaxHeight(),
            state = state,
            contentPadding = PaddingValues(vertical = rowHeight * (visibleRows / 2)),
            flingBehavior = rememberSnapFlingBehavior(state),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            items(count) { i ->
                val away = abs(i - centre)
                Box(
                    Modifier.fillMaxWidth().height(rowHeight).clickable(remember { androidx.compose.foundation.interaction.MutableInteractionSource() }, null) { scope.launch { state.animateScrollToItem(i) } },
                    contentAlignment = Alignment.Center,
                ) {
                    Text(
                        label(i),
                        style = AppType.number(if (away == 0) 28.sp else 21.sp),
                        color = if (away == 0) Palette.Lime else Palette.Text.copy(alpha = if (away == 1) 0.6f else 0.28f),
                        textAlign = TextAlign.Center,
                        maxLines = 1,
                    )
                }
            }
        }
    }
}

/** Plus and minus around a value, for goals. */
@Composable
fun ValueStepper(value: String, unit: String?, onMinus: () -> Unit, onPlus: () -> Unit, description: String, modifier: Modifier = Modifier, canGoDown: Boolean = true, canGoUp: Boolean = true) {
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
        CircleButton(AppIcons.Minus, "Less, $description", onMinus, size = 52.dp, enabled = canGoDown)
        Measurement(value, unit, 56.sp, Modifier.weight(1f, fill = false).padding(horizontal = 10.dp), unitSize = 24.sp, gap = 6.dp)
        CircleButton(AppIcons.Plus, "More, $description", onPlus, size = 52.dp, enabled = canGoUp)
    }
}

/** Rows inside one card, separated by hairlines. */
@Composable
fun CardGroup(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Column(modifier.fillMaxWidth().card()) { content() }
}

@Composable
fun RowDivider() = HorizontalRule(Modifier.padding(horizontal = 12.dp))
