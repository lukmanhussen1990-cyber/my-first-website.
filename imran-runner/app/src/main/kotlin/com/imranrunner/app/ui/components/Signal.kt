package com.imranrunner.app.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.core.tracking.SignalQuality
import kotlin.math.ceil

val SignalQuality.color: Color
    get() = when (this) {
        SignalQuality.NONE -> Palette.TextDisabled
        SignalQuality.POOR -> Palette.Danger
        SignalQuality.FAIR -> Palette.Warning
        else -> Palette.Lime
    }

@Composable
fun SignalBars(signal: SignalQuality, modifier: Modifier = Modifier, width: Dp = 21.dp, height: Dp = 18.dp, count: Int = SignalQuality.EXCELLENT.bars) {
    Canvas(modifier.size(width, height).semantics { contentDescription = signal.label }) {
        val n = count
        val lit = ceil(signal.bars * n / SignalQuality.EXCELLENT.bars.toFloat()).toInt()
        val gap = size.width * 0.12f
        val bar = (size.width - gap * (n - 1)) / n
        repeat(n) { i ->
            val h = size.height * (0.32f + 0.68f * i / (n - 1))
            drawRoundRect(
                if (i < lit) signal.color else Color(0xFF3C3C3C),
                Offset(i * (bar + gap), size.height - h),
                Size(bar, h),
                CornerRadius(bar * 0.22f),
            )
        }
    }
}
