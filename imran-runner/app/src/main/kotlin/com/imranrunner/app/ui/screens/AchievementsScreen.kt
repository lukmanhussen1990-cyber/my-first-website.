package com.imranrunner.app.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathMeasure
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.components.AppSheet
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.GoalBar
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.components.shrinkToFit
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.PlatformBackHandler
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.reducedMotion
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.analysis.Achievement
import com.imranrunner.core.analysis.AchievementGroup
import com.imranrunner.core.analysis.AchievementState
import com.imranrunner.core.format.Formats
import java.time.LocalDate
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

/** A hexagon with rounded corners, standing on its point. */
private fun hexagon(size: Size, inset: Float): Path {
    val r = size.minDimension / 2 - inset
    val c = Offset(size.width / 2, size.height / 2)
    val p = (0 until 6).map { i -> (PI / 3 * i - PI / 2).let { a -> Offset(c.x + (r * cos(a)).toFloat(), c.y + (r * sin(a)).toFloat()) } }
    return Path().apply {
        for (i in 0 until 6) {
            val a = p[i]
            val before = a + (p[(i + 5) % 6] - a) * 0.16f
            val after = a + (p[(i + 1) % 6] - a) * 0.16f
            if (i == 0) moveTo(before.x, before.y) else lineTo(before.x, before.y)
            quadraticBezierTo(a.x, a.y, after.x, after.y)
        }
        close()
    }
}

/** Lime when earned; otherwise its outline fills up with the progress made so far. */
@Composable
fun Badge(state: AchievementState, size: Dp, modifier: Modifier = Modifier) {
    val on = state.isUnlocked
    Box(modifier.size(size), contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) {
            val w = this.size.minDimension
            val outer = hexagon(this.size, w * 0.035f)
            drawPath(outer, if (on) Palette.Lime else Color(0xFF1C1C1C))
            if (on) {
                drawPath(hexagon(this.size, w * 0.095f), Palette.OnLime, style = Stroke(w * 0.022f))
            } else {
                drawPath(outer, Color(0xFF3B3B3B), style = Stroke(w * 0.045f, join = StrokeJoin.Round))
                if (state.progress > 0.01) {
                    val measure = PathMeasure().apply { setPath(outer, true) }
                    val part = Path()
                    measure.getSegment(0f, measure.length * state.progress.toFloat().coerceIn(0f, 1f), part, true)
                    drawPath(part, Palette.Lime, style = Stroke(w * 0.045f, cap = StrokeCap.Round, join = StrokeJoin.Round))
                }
            }
        }
        val text = state.achievement.badge
        Text(
            text, Modifier.padding(horizontal = size * 0.17f).shrinkToFit(),
            style = AppType.number((size.value * if (text.length <= 3) 0.36f else 0.28f).sp), color = if (on) Palette.OnLime else Color(0xFF7C7C7C), maxLines = 1, softWrap = false,
        )
    }
}

@Composable
fun AchievementsScreen(states: List<AchievementState>, dateOf: (AchievementState) -> LocalDate?, today: LocalDate, onOpenRun: (Long) -> Unit, onBack: () -> Unit) {
    var picked by remember { mutableStateOf<AchievementState?>(null) }
    var open by remember { mutableStateOf(false) }
    val done = states.count { it.isUnlocked }
    Page("ACHIEVEMENTS", onBack) {
        Column(Modifier.fillMaxWidth().card().padding(16.dp)) {
            Row(verticalAlignment = Alignment.Bottom) {
                Text("$done", style = AppType.number(46.sp), color = Palette.Lime)
                Text("of ${states.size} earned", Modifier.weight(1f).padding(start = 8.dp, bottom = 5.dp), style = AppType.rowTitle)
            }
            GoalBar(done.toDouble() / states.size.coerceAtLeast(1), Modifier.padding(top = 12.dp), height = 8.dp)
        }
        AchievementGroup.entries.forEach { group ->
            GroupLabel(group.label)
            states.filter { it.achievement.group == group }.chunked(3).forEach { row ->
                Row(Modifier.fillMaxWidth().padding(bottom = 10.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    row.forEach { s ->
                        Column(
                            Modifier.weight(1f).card().clickable(role = Role.Button) { picked = s; open = true }.semantics(mergeDescendants = true) {}.padding(horizontal = 6.dp, vertical = 12.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                        ) {
                            Badge(s, 70.dp)
                            Text(s.achievement.title, Modifier.padding(top = 9.dp), style = AppType.rowTitle.copy(fontSize = 15.5.sp, lineHeight = 18.sp), color = if (s.isUnlocked) Palette.Text else Palette.TextSecondary, textAlign = TextAlign.Center, minLines = 2, maxLines = 2)
                            val date = dateOf(s)
                            Text(if (date != null) Formats.day(date, today).substringAfter(", ") else "${(s.progress * 100).toInt()}%", Modifier.padding(top = 2.dp), style = AppType.rowBody.copy(fontSize = 14.sp), color = Palette.TextSecondary, maxLines = 1)
                        }
                    }
                    repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }
                }
            }
        }
    }
    picked?.let { s ->
        AppSheet(open, { open = false }, s.achievement.title) {
            Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
                Badge(s, 148.dp, Modifier.padding(vertical = 10.dp))
                Text(s.achievement.description, style = AppType.body, textAlign = TextAlign.Center)
                val date = dateOf(s)
                Text(
                    if (date != null) "Earned ${Formats.day(date, today)}" + (if (s.timesEarned > 1) ", ${s.timesEarned} times in total" else "") else "${(s.progress * 100).toInt()}% of the way",
                    Modifier.padding(top = 6.dp, bottom = 18.dp), style = AppType.rowBody, color = Palette.TextSecondary, textAlign = TextAlign.Center,
                )
                val run = s.runId
                if (run != null) GreyButton("OPEN THE RUN", { open = false; onOpenRun(run) }, Modifier.fillMaxWidth(), minHeight = 50.dp) else GoalBar(s.progress)
            }
        }
    }
}

private class Scrap(random: Random) {
    val x = random.nextFloat()
    val delay = random.nextFloat() * 0.35f
    val fall = 0.75f + random.nextFloat() * 0.5f
    val drift = (random.nextFloat() - 0.5f) * 0.25f
    val spin = 200f + random.nextFloat() * 500f
    val width = 5f + random.nextFloat() * 5f
    val height = 12f + random.nextFloat() * 12f
    val color = if (random.nextInt(5) == 0) Color.White else if (random.nextInt(3) == 0) Color(0xFF7FA825) else Palette.Lime
}

/** Shown once for every achievement a saved run has earned, one after the other. */
@Composable
fun Celebration(earned: List<Achievement>, onDone: () -> Unit) {
    var index by remember(earned) { mutableStateOf(0) }
    val current = earned.getOrNull(index)
    AnimatedVisibility(current != null, enter = fadeIn(tween(200)), exit = fadeOut(tween(220))) {
        var last by remember { mutableStateOf(current) }
        if (current != null) last = current
        val shown = last ?: return@AnimatedVisibility
        fun next() { if (index < earned.lastIndex) index++ else { index = earned.size; onDone() } }
        PlatformBackHandler(current != null) { next() }
        val still = reducedMotion()
        key(shown) {
            val pop = remember { Animatable(if (still) 1f else 0.2f) }
            val turn = remember { Animatable(if (still) 0f else -200f) }
            val text = remember { Animatable(if (still) 1f else 0f) }
            val fall = remember { Animatable(if (still) 1f else 0f) }
            val ring = remember { Animatable(if (still) 1f else 0f) }
            LaunchedEffect(Unit) { pop.animateTo(1f, spring(0.5f, Spring.StiffnessLow)) }
            LaunchedEffect(Unit) { turn.animateTo(0f, spring(0.75f, Spring.StiffnessVeryLow)) }
            LaunchedEffect(Unit) { text.animateTo(1f, tween(420, delayMillis = 380)) }
            LaunchedEffect(Unit) { ring.animateTo(1f, tween(900, delayMillis = 160)) }
            LaunchedEffect(Unit) { fall.animateTo(1f, tween(3_200, easing = LinearEasing)) }
            val scraps = remember { Random(shown.ordinal + 7).let { r -> List(70) { Scrap(r) } } }
            Box(Modifier.fillMaxSize().background(Color(0xF5080808)).clickable(remember { androidx.compose.foundation.interaction.MutableInteractionSource() }, null) {}) {
                if (!still) {
                    Canvas(Modifier.fillMaxSize()) {
                        scraps.forEach { s ->
                            val t = ((fall.value - s.delay) / (1 - s.delay) * 1.15f * s.fall)
                            if (t in 0f..1.2f) {
                                val at = Offset((s.x + s.drift * t + 0.015f * sin(t * 20 + s.x * 9)) * size.width, (-0.08f + 1.2f * t * t) * size.height)
                                rotate(s.spin * t, at) { drawRect(s.color, Offset(at.x - s.width.dp.toPx() / 2, at.y - s.height.dp.toPx() / 2), Size(s.width.dp.toPx(), s.height.dp.toPx() * (0.35f + 0.65f * kotlin.math.abs(cos(t * 14 + s.x * 6)))), alpha = (1.2f - t).coerceIn(0f, 1f)) }
                            }
                        }
                    }
                }
                Column(Modifier.fillMaxSize().topInset().bottomInset().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Spacer(Modifier.weight(1f))
                    Box(contentAlignment = Alignment.Center) {
                        Canvas(Modifier.size(250.dp)) {
                            val r = size.minDimension / 2 * (0.55f + 0.45f * ring.value)
                            drawCircle(Palette.Lime.copy(alpha = 0.5f * (1 - ring.value)), r, style = Stroke(5.dp.toPx()))
                        }
                        Badge(AchievementState(shown, 1L, progress = 1.0), 190.dp, Modifier.graphicsLayer { scaleX = pop.value; scaleY = pop.value; rotationY = turn.value; cameraDistance = 14 * density })
                    }
                    Column(Modifier.padding(top = 26.dp).graphicsLayer { alpha = text.value; translationY = 18.dp.toPx() * (1 - text.value) }.semantics(mergeDescendants = true) { liveRegion = LiveRegionMode.Assertive }, horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("ACHIEVEMENT UNLOCKED", style = AppType.spaced.copy(fontSize = 12.5.sp), color = Palette.Lime)
                        Text(shown.title.uppercase(), Modifier.padding(top = 12.dp).shrinkToFit(), style = AppType.poster(40.sp), maxLines = 1, softWrap = false)
                        Text(shown.description, Modifier.padding(top = 8.dp), style = AppType.body, color = Palette.TextSecondary, textAlign = TextAlign.Center)
                    }
                    Spacer(Modifier.weight(1.1f))
                    if (earned.size > 1) {
                        Row(Modifier.padding(bottom = 16.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            repeat(earned.size) { i -> Box(Modifier.size(width = if (i == index) 16.dp else 6.dp, height = 6.dp).clip(Shape.Pill).background(if (i == index) Palette.Lime else Color(0xFF4A4A4A))) }
                        }
                    }
                    BigButton(if (index < earned.lastIndex) "NEXT" else "DONE", { next() }, Modifier.widthIn(max = 420.dp).fillMaxWidth())
                }
            }
        }
    }
}
