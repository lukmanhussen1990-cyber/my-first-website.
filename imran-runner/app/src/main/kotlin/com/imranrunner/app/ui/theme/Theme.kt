package com.imranrunner.app.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.text.style.TextGeometricTransform
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.platform.AppFonts

object Palette {
    val Background = Color(0xFF080808)
    val Card = Color(0xFF181818)
    val CardRaised = Color(0xFF232323)
    val Border = Color(0xFF2B2B2B)
    val Outline = Color(0xFF5A5A5A)
    val Divider = Color(0xFF2E2E2E)
    val NavBar = Color(0xFF0E0E0E)
    val Button = Color(0xFF2D2D2D)
    val Track = Color(0xFF454545)
    val RowStripe = Color(0xFF151617)

    val Lime = Color(0xFFC1FF38)
    val OnLime = Color(0xFF080808)
    val Text = Color(0xFFFFFFFF)
    val TextSecondary = Color(0xFFA0A0A0)
    val TextDisabled = Color(0xFF6A6A6A)

    val Danger = Color(0xFFFF6B5E)
    val Warning = Color(0xFFFFC247)
    val MapLand = Color(0xFF1B1C1E)
}

object Shape {
    val Card = RoundedCornerShape(14.dp)
    val Button = RoundedCornerShape(14.dp)
    val Field = RoundedCornerShape(12.dp)
    val Small = RoundedCornerShape(10.dp)
    val Pill = RoundedCornerShape(50)
    val Sheet = RoundedCornerShape(topStart = 22.dp, topEnd = 22.dp)
}

object AppType {
    /** Exactly as tall as the letters: keeps big numbers optically centred. */
    private val tight = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.Both)

    private fun style(
        family: FontFamily,
        size: TextUnit,
        weight: FontWeight,
        line: Float,
        spacing: TextUnit = TextUnit.Unspecified,
        italic: Boolean = false,
    ) = TextStyle(
        fontFamily = family,
        fontSize = size,
        fontWeight = weight,
        fontStyle = if (italic) FontStyle.Italic else FontStyle.Normal,
        lineHeight = line.em,
        letterSpacing = spacing,
        lineHeightStyle = tight,
    )

    /** Measurements: the athletic italics of the whole app. [ticking] digits share one width so they do not jump. */
    fun number(size: TextUnit, ticking: Boolean = false) =
        style(AppFonts.display, size, FontWeight.ExtraBold, 1.0f, italic = true).copy(fontFeatureSettings = if (ticking) "tnum" else null)

    /** The unit beside a measurement. */
    fun unit(size: TextUnit) = style(AppFonts.display, size, FontWeight.Bold, 1.0f, italic = true)

    fun poster(size: TextUnit) = style(AppFonts.poster, size, FontWeight.Normal, 1.1f)

    val screenTitle = style(AppFonts.display, 28.sp, FontWeight.Bold, 1.15f).copy(textGeometricTransform = TextGeometricTransform(scaleX = 1.1f))
    val section = style(AppFonts.display, 21.sp, FontWeight.Bold, 1.2f).copy(textGeometricTransform = TextGeometricTransform(scaleX = 1.07f))
    val rowTitle = style(AppFonts.display, 18.sp, FontWeight.SemiBold, 1.25f, 0.01.em)
    val rowBody = style(AppFonts.display, 16.sp, FontWeight.Medium, 1.25f, 0.01.em)
    val label = style(AppFonts.display, 15.sp, FontWeight.Medium, 1.2f, 0.04.em)
    val button = style(AppFonts.display, 23.sp, FontWeight.Bold, 1.0f, 0.02.em)
    val buttonItalic = style(AppFonts.display, 25.sp, FontWeight.Bold, 1.0f, 0.01.em, italic = true)
    val brand = style(AppFonts.display, 22.sp, FontWeight.Bold, 1.0f, italic = true)

    val greeting = style(AppFonts.body, 27.sp, FontWeight.SemiBold, 1.2f, (-0.01).em)
    val spaced = style(AppFonts.body, 11.sp, FontWeight.Normal, 1.3f, 0.24.em)
    val caps = style(AppFonts.body, 14.sp, FontWeight.SemiBold, 1.3f, 0.03.em)
    val appBar = style(AppFonts.body, 15.sp, FontWeight.SemiBold, 1.3f, 0.08.em)
    val bodyStrong = style(AppFonts.body, 15.sp, FontWeight.Medium, 1.4f)
    val body = style(AppFonts.body, 15.sp, FontWeight.Normal, 1.45f)
    val small = style(AppFonts.body, 13.sp, FontWeight.Normal, 1.4f)
    val tiny = style(AppFonts.body, 11.sp, FontWeight.Medium, 1.3f)
}

@Composable
fun AppTheme(content: @Composable () -> Unit) {
    val colors = darkColorScheme(
        primary = Palette.Lime,
        onPrimary = Palette.OnLime,
        primaryContainer = Palette.Lime,
        onPrimaryContainer = Palette.OnLime,
        secondary = Palette.Lime,
        onSecondary = Palette.OnLime,
        tertiary = Palette.Lime,
        onTertiary = Palette.OnLime,
        background = Palette.Background,
        onBackground = Palette.Text,
        surface = Palette.Card,
        onSurface = Palette.Text,
        surfaceVariant = Palette.CardRaised,
        onSurfaceVariant = Palette.TextSecondary,
        surfaceTint = Palette.Card,
        outline = Palette.Outline,
        outlineVariant = Palette.Border,
        error = Palette.Danger,
        onError = Palette.OnLime,
    )
    val typography = Typography(
        headlineMedium = AppType.screenTitle,
        titleLarge = AppType.section,
        titleMedium = AppType.rowTitle,
        bodyLarge = AppType.body,
        bodyMedium = AppType.body,
        bodySmall = AppType.small,
        labelLarge = AppType.button,
        labelMedium = AppType.label,
        labelSmall = AppType.tiny,
    )
    MaterialTheme(colors, Shapes(small = Shape.Small, medium = Shape.Card, large = Shape.Card), typography) {
        // Large system fonts are followed up to the point where measurements no longer fit side by side.
        val density = LocalDensity.current
        val limited = remember(density) { Density(density.density, density.fontScale.coerceAtMost(1.3f)) }
        CompositionLocalProvider(LocalContentColor provides Palette.Text, LocalTextStyle provides AppType.body, LocalDensity provides limited, content = content)
    }
}
