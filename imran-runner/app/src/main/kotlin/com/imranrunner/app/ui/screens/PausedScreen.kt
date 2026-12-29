package com.imranrunner.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.BarIcon
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.BrandHeader
import com.imranrunner.app.ui.components.ButtonLook
import com.imranrunner.app.ui.components.CardGroup
import com.imranrunner.app.ui.components.CircleButton
import com.imranrunner.app.ui.components.ConfirmDialog
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.LinkRow
import com.imranrunner.app.ui.components.MapRuler
import com.imranrunner.app.ui.components.Measurement
import com.imranrunner.app.ui.components.Metric
import com.imranrunner.app.ui.components.RowDivider
import com.imranrunner.app.ui.components.VerticalRule
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.components.shrinkToFit
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.LiveStats

data class PausedState(val stats: LiveStats, val unit: UnitSystem = UnitSystem.METRIC, val metersPerDp: Double? = null, val following: Boolean = false)

class PausedActions(
    val onResume: () -> Unit = {},
    val onFinish: () -> Unit = {},
    val onDiscard: () -> Unit = {},
    val onRecenter: () -> Unit = {},
    val onSettings: () -> Unit = {},
    val onGps: () -> Unit = {},
    val onPremium: () -> Unit = {},
)

private val ElapsedStyle: TextStyle get() = AppType.rowBody.copy(fontSize = 15.sp, fontFeatureSettings = "tnum")

@Composable
fun PausedScreen(state: PausedState, actions: PausedActions, map: @Composable (Modifier) -> Unit) {
    var menu by remember { mutableStateOf(false) }
    var discarding by remember { mutableStateOf(false) }
    val s = state.stats
    val unit = state.unit
    val onFoot = s.activity.isOnFoot
    BoxWithConstraints(Modifier.fillMaxSize().background(Palette.Background).topInset(), contentAlignment = Alignment.TopCenter) {
        val roomy = maxHeight >= 660.dp
        Column(Modifier.widthIn(max = 640.dp).fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally) {
            BrandHeader(actions.onPremium) { BarIcon(AppIcons.More, "More options", { menu = true }) }
            Row(Modifier.padding(top = if (roomy) 14.dp else 0.dp).semantics { liveRegion = LiveRegionMode.Polite }, verticalAlignment = Alignment.CenterVertically) {
                Icon(AppIcons.Pause, null, Modifier.size(24.dp), tint = Palette.Lime)
                Text("PAUSED", Modifier.padding(start = 9.dp), style = AppType.button.copy(fontSize = 26.sp, fontStyle = FontStyle.Italic, fontWeight = FontWeight.Bold))
            }
            Measurement(
                Formats.distance(s.distanceM, unit), unit.distanceLabel, if (roomy) 108.sp else 84.sp,
                Modifier.padding(top = if (roomy) 14.dp else 4.dp, start = 16.dp, end = 16.dp), unitSize = if (roomy) 36.sp else 31.sp, gap = 5.dp,
            )
            Row(Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = if (roomy) 18.dp else 8.dp), verticalAlignment = Alignment.CenterVertically) {
                Metric(AppIcons.Stopwatch, Formats.duration(s.movingMs), null, "TIME", Modifier.weight(1f), valueSize = 31.sp)
                VerticalRule(if (roomy) 66.dp else 58.dp)
                if (onFoot) {
                    Metric(AppIcons.Gauge, Formats.pace(s.averagePaceSecPerKm, unit), unit.paceLabel, "PACE", Modifier.weight(1f), valueSize = 31.sp)
                } else {
                    Metric(AppIcons.Gauge, Formats.speed(s.averageSpeedMps, unit), unit.speedLabel, "AVG SPEED", Modifier.weight(1f), valueSize = 31.sp)
                }
            }
            val elapsed = "Elapsed ${Formats.duration(s.elapsedMs)}, of which ${Formats.duration(s.pausedMs)} paused"
            if (roomy) Text(elapsed, Modifier.padding(bottom = 14.dp, start = 16.dp, end = 16.dp).shrinkToFit(), style = ElapsedStyle, color = Palette.TextSecondary, maxLines = 1, softWrap = false)
            Box(Modifier.weight(1f).fillMaxWidth().padding(horizontal = 11.dp).card(color = Palette.MapLand)) {
                map(Modifier.fillMaxSize())
                if (!roomy) Text(elapsed, Modifier.align(Alignment.TopCenter).padding(8.dp).clip(Shape.Pill).background(Color(0xE6101010)).padding(horizontal = 12.dp, vertical = 5.dp).shrinkToFit(), style = ElapsedStyle, maxLines = 1, softWrap = false)
                if (state.metersPerDp != null) MapRuler(state.metersPerDp, unit == UnitSystem.METRIC, Modifier.align(Alignment.BottomStart).padding(bottom = 20.dp), maxWidth = 92.dp)
                CircleButton(AppIcons.Navigation, "Show my position", actions.onRecenter, Modifier.align(Alignment.BottomEnd).padding(10.dp), size = 42.dp, iconSize = 19.dp, color = Color(0xF20A0A0A), border = Palette.Text, tint = if (state.following) Palette.Lime else Palette.Text)
            }
            Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp).padding(top = if (roomy) 18.dp else 11.dp, bottom = if (roomy) 18.dp else 11.dp), verticalArrangement = Arrangement.spacedBy(if (roomy) 11.dp else 8.dp)) {
                val height = if (roomy) 58.dp else 48.dp
                BigButton("RESUME", actions.onResume, Modifier.fillMaxWidth(), icon = AppIcons.Play, iconSize = 22.dp, look = ButtonLook.ITALIC, minHeight = height)
                GreyButton("FINISH", actions.onFinish, Modifier.fillMaxWidth(), icon = AppIcons.Stop, look = ButtonLook.ITALIC, minHeight = height)
            }
        }
    }
    AppSheet(menu, { menu = false }, "Paused activity") {
        CardGroup {
            LinkRow("Recording settings", { menu = false; actions.onSettings() }, body = "Auto-pause, voice coach, GPS", icon = AppIcons.Settings)
            RowDivider()
            LinkRow("GPS signal", { menu = false; actions.onGps() }, icon = AppIcons.Satellite)
            RowDivider()
            LinkRow("Discard activity", { menu = false; discarding = true }, body = "Delete it without saving", icon = AppIcons.Trash, tint = Palette.Danger, titleColor = Palette.Danger)
        }
    }
    ConfirmDialog(
        discarding,
        "Discard this activity?",
        "${Formats.distance(s.distanceM, unit)} ${unit.distanceLabel} in ${Formats.duration(s.movingMs)} will be deleted for good. This cannot be undone.",
        "DISCARD",
        { discarding = false; actions.onDiscard() },
        { discarding = false },
        dismiss = "KEEP",
        danger = true,
        icon = AppIcons.Trash,
    )
}
