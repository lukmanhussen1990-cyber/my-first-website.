package com.imranrunner.app.ui.screens

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.BiasAlignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.rememberVectorPainter
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.min
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.ButtonLook
import com.imranrunner.app.ui.components.VerticalRule
import com.imranrunner.app.ui.components.shrinkToFit
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.icons.Wordmark
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.heroPhoto
import com.imranrunner.app.ui.platform.reducedMotion
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Shape

@Composable
fun WelcomeScreen(onStart: () -> Unit) {
    val still = reducedMotion()
    val photo = remember { Animatable(if (still) 1f else 0f) }
    val content = remember { Animatable(if (still) 1f else 0f) }
    LaunchedEffect(Unit) { photo.animateTo(1f, tween(1_100, easing = FastOutSlowInEasing)) }
    LaunchedEffect(Unit) { content.animateTo(1f, tween(700, delayMillis = 250, easing = FastOutSlowInEasing)) }
    BoxWithConstraints(Modifier.fillMaxSize().background(Color.Black)) {
        // Phones range from 3:2 to 21:9; the runner keeps his place above the logo on all of them.
        val tall = maxHeight / maxWidth
        val short = maxHeight < 620.dp
        val logo = min(maxWidth * 0.62f, min(maxHeight * 0.42f, 300.dp))
        val zoom = if (tall > 1.9f) 1.16f else 1.2f
        Image(
            heroPhoto(),
            null,
            Modifier.fillMaxSize().graphicsLayer {
                alpha = photo.value
                val s = zoom + 0.05f * (1 - photo.value)
                scaleX = s
                scaleY = s
                transformOrigin = TransformOrigin(0.44f, if (tall > 1.9f) 0.24f else 0.36f)
                translationY = -size.height * (if (tall > 1.9f) 0.045f else 0.075f)
            },
            alignment = BiasAlignment(-0.28f, -0.62f),
            contentScale = ContentScale.Crop,
            colorFilter = ColorFilter.tint(Color(0xFFC4C4C4), BlendMode.Modulate),
        )
        // The photo itself falls into the dark towards the ground; this keeps the words readable on every screen shape.
        Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0f to Color.Transparent, (if (short) 0.18f else 0.42f) to Color.Transparent, (if (short) 0.62f else 0.72f) to Color(0xC2050505), 1f to Color(0xFF050505))))
        Column(
            Modifier
                .align(Alignment.BottomCenter)
                .widthIn(max = 480.dp)
                .fillMaxWidth()
                .bottomInset()
                .padding(start = 22.dp, end = 22.dp, bottom = if (short) 14.dp else 28.dp)
                .graphicsLayer {
                    alpha = content.value
                    translationY = 26.dp.toPx() * (1 - content.value)
                },
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Image(rememberVectorPainter(Wordmark.image), "Imran Runner", Modifier.width(logo).aspectRatio(Wordmark.WIDTH / Wordmark.HEIGHT))
            Text("PREMIUM RUNNING TRACKER", Modifier.padding(top = 20.dp).shrinkToFit(), style = AppType.spaced.copy(fontSize = 13.sp), maxLines = 1, softWrap = false)
            Row(Modifier.fillMaxWidth().padding(top = if (short) 20.dp else 30.dp), verticalAlignment = Alignment.CenterVertically) {
                Feature(AppIcons.Pin, "TRACK\nRUNS", Modifier.weight(1f))
                VerticalRule(38.dp, color = Color(0xFF6E6E6E))
                Feature(AppIcons.Rising, "ANALYZE\nPROGRESS", Modifier.weight(1f))
                VerticalRule(38.dp, color = Color(0xFF6E6E6E))
                Feature(AppIcons.Trophy, "REACH\nYOUR GOALS", Modifier.weight(1f))
            }
            Spacer(Modifier.height(if (short) 20.dp else 32.dp))
            BigButton("GET STARTED", onStart, Modifier.fillMaxWidth(), look = ButtonLook.SANS, shape = Shape.Button)
        }
    }
}

@Composable
private fun Feature(icon: ImageVector, label: String, modifier: Modifier) {
    Column(modifier.semantics(mergeDescendants = true) {}, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Icon(icon, null, Modifier.size(25.dp))
        Box(Modifier.shrinkToFit()) {
            Text(label, style = AppType.tiny.copy(fontWeight = FontWeight.SemiBold, letterSpacing = 0.5.sp, lineHeight = 15.sp), textAlign = TextAlign.Center)
        }
    }
}
