// Outlines from Lucide (ISC) and Tabler Icons (MIT), plus IMRAN RUNNER's own glyphs.
// Licences: assets/licenses. Everything sits on a 24-unit grid.
package com.imranrunner.app.ui.icons

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathFillType
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.addPathNodes
import androidx.compose.ui.unit.dp

object AppIcons {
    val Home: ImageVector by icon("Home") {
        line("M3.7 10.6L12 3.5l8.3 7.1v8.2a1.8 1.8 0 0 1-1.8 1.8H5.5a1.8 1.8 0 0 1-1.8-1.8z")
        line("M9.7 20.4v-4a1.1 1.1 0 0 1 1.1-1.1h2.4a1.1 1.1 0 0 1 1.1 1.1v4")
    }
    val HomeFilled: ImageVector by icon("HomeFilled") {
        fillEvenOdd("M11.2 2.9L2.9 10.1c-.4.4-.6.9-.6 1.4v7.6c0 1.2 1 2.1 2.1 2.1h15.2c1.1 0 2.1-.9 2.1-2.1v-7.6c0-.5-.2-1-.6-1.4L12.8 2.9a1.2 1.2 0 0 0-1.6 0zM9.3 21.2v-5.4a1 1 0 0 1 1-1h3.4a1 1 0 0 1 1 1v5.4z")
    }
    val Runner: ImageVector by icon("Runner") {
        fill("M15.25 4.4a2.35 2.35 0 1 0 4.7 0a2.35 2.35 0 1 0 -4.7 0z")
        fill("M12.6 7.1L9.4 12.2c-.6 1-.4 1.6.5 2.2l1.9.9 2-1.7 3.3-4.3c-.5-1-1.5-2.2-4.5-2.2z")
        line("M7.3 10.1l2.2-2.2c.5-.5 1.1-.8 1.8-.8h2.1c1.5 0 2.5.6 3.2 1.8l1 1.8c.4.7.9.9 1.7.7l2-.6", 2.3f)
        line("M11.4 13.7l3.7 2.6c.7.5.8 1.1.4 1.8l-2 3.6", 2.4f)
        line("M9.3 15.9l-.8 1.2c-.4.5-.8.7-1.4.7H3.4", 2.3f)
    }
    val Bars: ImageVector by icon("Bars") {
        line("M6 14.8v5", 2.0f)
        line("M12 10v9.8", 2.0f)
        line("M18 4.6v15.2", 2.0f)
    }
    val Rising: ImageVector by icon("Rising") {
        line("M4.4 15.4v5", 3.0f)
        line("M9.5 11.6v8.8", 3.0f)
        line("M14.6 7.8v12.6", 3.0f)
        line("M19.7 3.8v16.6", 3.0f)
    }
    val BarsFilled: ImageVector by icon("BarsFilled") {
        line("M5.6 15.6v3.6", 4.0f)
        line("M12 10.6v8.6", 4.0f)
        line("M18.4 5.4v13.8", 4.0f)
    }
    val User: ImageVector by icon("User") {
        line("M7.9 7.4a4.1 4.1 0 1 0 8.2 0a4.1 4.1 0 1 0 -8.2 0z")
        line("M4.6 19.4c0-3.1 2.4-5 5.3-5h4.2c2.9 0 5.3 1.9 5.3 5 0 .8-.6 1.4-1.4 1.4H6c-.8 0-1.4-.6-1.4-1.4z")
    }
    val Crown: ImageVector by icon("Crown") {
        line("M4 8.6l2.4 9.6h11.2L20 8.6l-4.6 3.6L12 6.4l-3.4 5.8z")
        fill("M2.85 7.4a1.15 1.15 0 1 0 2.3 0a1.15 1.15 0 1 0 -2.3 0z")
        fill("M10.85 5.1a1.15 1.15 0 1 0 2.3 0a1.15 1.15 0 1 0 -2.3 0z")
        fill("M18.85 7.4a1.15 1.15 0 1 0 2.3 0a1.15 1.15 0 1 0 -2.3 0z")
    }
    val ChevronRight: ImageVector by icon("ChevronRight") {
        line("m9 18 6-6-6-6")
    }
    val ChevronLeft: ImageVector by icon("ChevronLeft") {
        line("m15 18-6-6 6-6")
    }
    val ChevronDown: ImageVector by icon("ChevronDown") {
        line("m6 9 6 6 6-6")
    }
    val ChevronUp: ImageVector by icon("ChevronUp") {
        line("m18 15-6-6-6 6")
    }
    val ArrowLeft: ImageVector by icon("ArrowLeft") {
        line("m12 19-7-7 7-7")
        line("M19 12H5")
    }
    val ArrowRight: ImageVector by icon("ArrowRight") {
        line("M5 12h14")
        line("m12 5 7 7-7 7")
    }
    val ArrowUp: ImageVector by icon("ArrowUp") {
        line("m5 12 7-7 7 7")
        line("M12 19V5")
    }
    val ArrowDown: ImageVector by icon("ArrowDown") {
        line("M12 5v14")
        line("m19 12-7 7-7-7")
    }
    val More: ImageVector by icon("More") {
        fill("M10.3 5a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0 -3.4 0z")
        fill("M10.3 12a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0 -3.4 0z")
        fill("M10.3 19a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0 -3.4 0z")
    }
    val Stopwatch: ImageVector by icon("Stopwatch") {
        line("M4.3 13.6a7.7 7.7 0 1 0 15.4 0a7.7 7.7 0 1 0 -15.4 0z")
        line("M9.9 2.5h4.2")
        line("M12 2.7v3")
        line("M12 9.9v4")
        line("M18.1 6.2l1.3 1.3")
    }
    val Gauge: ImageVector by icon("Gauge") {
        line("M5.4 18.6A9 9 0 1 1 18.6 18.6")
        line("M11.4 14.1L15.7 9.6")
        line("M12 6.4v.7", 1.4f)
        line("M7.9 8.2l.4.4", 1.4f)
        line("M6.2 12.4h.6", 1.4f)
        line("M17.2 12.4h.6", 1.4f)
        fill("M9.55 14.4a1.55 1.55 0 1 0 3.1 0a1.55 1.55 0 1 0 -3.1 0z")
    }
    val Heart: ImageVector by icon("Heart") {
        line("M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5")
    }
    val HeartPulse: ImageVector by icon("HeartPulse") {
        line("M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5")
        line("M3.22 13H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27")
    }
    val HeartFilled: ImageVector by icon("HeartFilled") {
        fill("M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5")
    }
    val Flame: ImageVector by icon("Flame") {
        line("M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4")
    }
    val Mountain: ImageVector by icon("Mountain") {
        line("M9.895 2.553a1 1 0 0 0-1.777-.021l-.061.135-6 17A1 1 0 0 0 3 21h18a1 1 0 0 0 .942-1.336l-5-14a1 1 0 0 0-1.717-.296l-1.208 1.993a1 1 0 0 1-1.752-.067z")
    }
    val Steps: ImageVector by icon("Steps") {
        line("M4 16v-2.38C4 11.5 2.97 10.5 3 8c.03-2.72 1.49-6 4.5-6C9.37 2 10 3.8 10 5.5c0 3.11-2 5.66-2 8.68V16a2 2 0 1 1-4 0")
        line("M20 20v-2.38c0-2.12 1.03-3.12 1-5.62-.03-2.72-1.49-6-4.5-6C14.63 6 14 7.8 14 9.5c0 3.11 2 5.66 2 8.68V20a2 2 0 1 0 4 0")
        line("M16 17h4")
        line("M4 13h4")
    }
    val Bolt: ImageVector by icon("Bolt") {
        line("M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z")
    }
    val TrendingUp: ImageVector by icon("TrendingUp") {
        line("M16 7h6v6")
        line("m22 7-8.5 8.5-5-5L2 17")
    }
    val Activity: ImageVector by icon("Activity") {
        line("M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2")
    }
    val Road: ImageVector by icon("Road") {
        line("M8.2 4L4.3 20")
        line("M15.8 4l3.9 16")
        line("M12 4.3v2.4")
        line("M12 10.8v2.6")
        line("M12 17.4v2.4")
    }
    val RoutePin: ImageVector by icon("RoutePin") {
        line("M17.3 2.6a3.7 3.7 0 0 1 3.7 3.7c0 2.5-3.7 5.6-3.7 5.6s-3.7-3.1-3.7-5.6a3.7 3.7 0 0 1 3.7-3.7z")
        line("M14.2 12.6H7.4a2.2 2.2 0 0 0 0 4.4h6.4a2.2 2.2 0 0 1 0 4.4H3.4")
        fill("M16.2 6.3a1.1 1.1 0 1 0 2.2 0a1.1 1.1 0 1 0 -2.2 0z")
    }
    val Shoe: ImageVector by icon("Shoe") {
        line("M1.713 11.854C3.011 11.979 4.302 11.209 4.604 9.82L4.907 8.431L13.915 10.912C14.945 11.173 16.063 11.164 17.089 10.754L18.918 10.159C20.256 9.701 21.512 10.184 22.102 11.342L22.42 11.966L5.758 20.455L1.945 12.971L1.713 11.854Z")
        line("M5.713 20.366 6.258 21.435C6.666 22.237 7.608 22.543 8.41 22.135L22.22 15.098C23.022 14.689 23.328 13.748 22.92 12.946L22.375 11.877")
        line("M8.582 9.477 8.108 11.851")
        line("M11.45 10.26 10.976 12.634")
        line("M3.897 16.802C5.857 15.803 7.651 16.461 9.097 18.417")
    }
    val Cadence: ImageVector by icon("Cadence") {
        line("M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2")
    }
    val Pin: ImageVector by icon("Pin") {
        line("M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0")
        line("M9 10a3 3 0 1 0 6 0a3 3 0 1 0 -6 0z")
    }
    val Map: ImageVector by icon("Map") {
        line("M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z")
        line("M15 5.764v15")
        line("M9 3.236v15")
    }
    val Recenter: ImageVector by icon("Recenter") {
        line("M5.2 12a6.8 6.8 0 1 0 13.6 0a6.8 6.8 0 1 0 -13.6 0z")
        line("M12 2v3.2")
        line("M12 18.8V22")
        line("M2 12h3.2")
        line("M18.8 12H22")
        fill("M9.5 12a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0z")
    }
    val Layers: ImageVector by icon("Layers") {
        line("M12.9 3.9l7.5 3.9c.7.4.7 1.3 0 1.7l-7.5 3.9c-.6.3-1.2.3-1.8 0L3.6 9.5c-.7-.4-.7-1.3 0-1.7l7.5-3.9c.6-.3 1.2-.3 1.8 0z")
        line("M3.4 14.4l7.7 4.1c.6.3 1.2.3 1.8 0l7.7-4.1")
    }
    val Navigation: ImageVector by icon("Navigation") {
        fill("M20.4 2.6L3.2 9.9c-1 .4-.9 1.8.1 2.1l6.9 1.8 1.8 6.9c.3 1 1.7 1.1 2.1.1L21.4 3.6c.3-.6-.3-1.3-1-1z")
    }
    val Lock: ImageVector by icon("Lock") {
        line("M5 11h14a2 2 0 0 1 2 2v7a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-7a2 2 0 0 1 2 -2z")
        line("M7 11V7a5 5 0 0 1 10 0v4")
    }
    val Unlock: ImageVector by icon("Unlock") {
        line("M5 11h14a2 2 0 0 1 2 2v7a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-7a2 2 0 0 1 2 -2z")
        line("M7 11V7a5 5 0 0 1 9.9-1")
    }
    val Flag: ImageVector by icon("Flag") {
        line("M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528")
    }
    val Satellite: ImageVector by icon("Satellite") {
        line("m13.5 6.5-3.148-3.148a1.205 1.205 0 0 0-1.704 0L6.352 5.648a1.205 1.205 0 0 0 0 1.704L9.5 10.5")
        line("M16.5 7.5 19 5")
        line("m17.5 10.5 3.148 3.148a1.205 1.205 0 0 1 0 1.704l-2.296 2.296a1.205 1.205 0 0 1-1.704 0L13.5 14.5")
        line("M9 21a6 6 0 0 0-6-6")
        line("M9.352 10.648a1.205 1.205 0 0 0 0 1.704l2.296 2.296a1.205 1.205 0 0 0 1.704 0l4.296-4.296a1.205 1.205 0 0 0 0-1.704l-2.296-2.296a1.205 1.205 0 0 0-1.704 0z")
    }
    val WifiOff: ImageVector by icon("WifiOff") {
        line("M12 20h.01")
        line("M8.5 16.429a5 5 0 0 1 7 0")
        line("M5 12.859a10 10 0 0 1 5.17-2.69")
        line("M19 12.859a10 10 0 0 0-2.007-1.523")
        line("M2 8.82a15 15 0 0 1 4.177-2.643")
        line("M22 8.82a15 15 0 0 0-11.288-3.764")
        line("m2 2 20 20")
    }
    val Globe: ImageVector by icon("Globe") {
        line("M2 12a10 10 0 1 0 20 0a10 10 0 1 0 -20 0z")
        line("M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20")
        line("M2 12h20")
    }
    val Target: ImageVector by icon("Target") {
        line("M2.8 12a9.2 9.2 0 1 0 18.4 0a9.2 9.2 0 1 0 -18.4 0z")
        line("M6.8 12a5.2 5.2 0 1 0 10.4 0a5.2 5.2 0 1 0 -10.4 0z")
        fill("M10.3 12a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0 -3.4 0z")
    }
    val TargetArrow: ImageVector by icon("TargetArrow") {
        line("M11 12a1 1 0 1 0 2 0a1 1 0 1 0 -2 0")
        line("M12 7a5 5 0 1 0 5 5")
        line("M13 3.055a9 9 0 1 0 7.941 7.945")
        line("M15 6v3h3l3 -3h-3v-3l-3 3")
        line("M15 9l-3 3")
    }
    val Walker: ImageVector by icon("Walker") {
        fill("M10.95 3.9a2.15 2.15 0 1 0 4.3 0a2.15 2.15 0 1 0 -4.3 0z")
        line("M12.7 8.4L11.6 14", 3.0f)
        line("M12.4 7.9L9.6 9.9c-.4.3-.6.6-.7 1l-.5 2.3", 2.1f)
        line("M13.2 8.4l1.7 2.6c.3.4.6.6 1 .7l1.9.4", 2.1f)
        line("M11.7 14.2l2.3 2.4c.3.3.5.7.6 1.1l.7 4", 2.3f)
        line("M10.9 15.6l-.7 2.1c-.1.4-.3.7-.6 1l-2.1 2.8", 2.3f)
    }
    val Bike: ImageVector by icon("Bike") {
        line("M12 17.5v-2.672a2 2 0 0 0-.586-1.414l-2.006-2.006a.5.5 0 0 1 .053-.754l3.116-2.337a.5.5 0 0 1 .716.123l1.113 1.67a2 2 0 0 0 1.664.89H17")
        line("M15 5a1 1 0 1 0 2 0a1 1 0 1 0 -2 0z")
        line("M15 17.5a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0 -7 0z")
        line("M2 17.5a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0 -7 0z")
        fill("M14 5a1 1 0 1 0 2 0a1 1 0 1 0 -2 0z")
    }
    val Play: ImageVector by icon("Play") {
        fill("M6.5 4.3v15.4c0 1.2 1.3 1.9 2.3 1.3l12-7.7c.9-.6.9-2 0-2.6l-12-7.7c-1-.6-2.3.1-2.3 1.3z")
    }
    val Pause: ImageVector by icon("Pause") {
        fill("M6.3 3.6h2.4a1.1 1.1 0 0 1 1.1 1.1v14.6a1.1 1.1 0 0 1 -1.1 1.1h-2.4a1.1 1.1 0 0 1 -1.1 -1.1v-14.6a1.1 1.1 0 0 1 1.1 -1.1z")
        fill("M15.3 3.6h2.4a1.1 1.1 0 0 1 1.1 1.1v14.6a1.1 1.1 0 0 1 -1.1 1.1h-2.4a1.1 1.1 0 0 1 -1.1 -1.1v-14.6a1.1 1.1 0 0 1 1.1 -1.1z")
    }
    val Stop: ImageVector by icon("Stop") {
        fill("M6.6 4h10.8a2.6 2.6 0 0 1 2.6 2.6v10.8a2.6 2.6 0 0 1 -2.6 2.6h-10.8a2.6 2.6 0 0 1 -2.6 -2.6v-10.8a2.6 2.6 0 0 1 2.6 -2.6z")
    }
    val Music: ImageVector by icon("Music") {
        line("M9 18V5.6L20.4 3.2V16")
        fill("M3.4 18a2.9 2.9 0 1 0 5.8 0a2.9 2.9 0 1 0 -5.8 0z")
        fill("M14.8 16a2.9 2.9 0 1 0 5.8 0a2.9 2.9 0 1 0 -5.8 0z")
    }
    val Volume: ImageVector by icon("Volume") {
        line("M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z")
        line("M16 9a5 5 0 0 1 0 6")
        line("M19.364 18.364a9 9 0 0 0 0-12.728")
    }
    val VolumeOff: ImageVector by icon("VolumeOff") {
        line("M11 4.702a.7.7 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.7.7 0 0 0 11 19.298z")
        line("m16.5 14.5 5-5")
        line("m16.5 9.5 5 5")
    }
    val Next: ImageVector by icon("Next") {
        line("M21 4v16")
        line("M6.029 4.285A2 2 0 0 0 3 6v12a2 2 0 0 0 3.029 1.715l9.997-5.998a2 2 0 0 0 .003-3.432z")
    }
    val Previous: ImageVector by icon("Previous") {
        line("M17.971 4.285A2 2 0 0 1 21 6v12a2 2 0 0 1-3.029 1.715l-9.997-5.998a2 2 0 0 1-.003-3.432z")
        line("M3 20V4")
    }
    val Headphones: ImageVector by icon("Headphones") {
        line("M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3")
    }
    val Speech: ImageVector by icon("Speech") {
        line("M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z")
    }
    val Settings: ImageVector by icon("Settings") {
        line("M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915")
        line("M9 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0z")
    }
    val Check: ImageVector by icon("Check") {
        line("M4.8 12.6l4.7 4.7L19.4 7.2", 2.4f)
    }
    val Close: ImageVector by icon("Close") {
        line("M18 6 6 18")
        line("m6 6 12 12")
    }
    val Plus: ImageVector by icon("Plus") {
        line("M5 12h14")
        line("M12 5v14")
    }
    val Minus: ImageVector by icon("Minus") {
        line("M5 12h14")
    }
    val Pencil: ImageVector by icon("Pencil") {
        line("M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z")
        line("m15 5 4 4")
    }
    val Save: ImageVector by icon("Save") {
        line("M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z")
        line("M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7")
        line("M7 3v4a1 1 0 0 0 1 1h7")
    }
    val Share: ImageVector by icon("Share") {
        line("M15 5a3 3 0 1 0 6 0a3 3 0 1 0 -6 0z")
        line("M3 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0z")
        line("M15 19a3 3 0 1 0 6 0a3 3 0 1 0 -6 0z")
        line("M8.59 13.51L15.42 17.49")
        line("M15.41 6.51L8.59 10.49")
    }
    val Download: ImageVector by icon("Download") {
        line("M12 15V3")
        line("M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4")
        line("m7 10 5 5 5-5")
    }
    val Upload: ImageVector by icon("Upload") {
        line("M12 3v12")
        line("m17 8-5-5-5 5")
        line("M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4")
    }
    val Trash: ImageVector by icon("Trash") {
        line("M10 11v6")
        line("M14 11v6")
        line("M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6")
        line("M3 6h18")
        line("M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2")
    }
    val Camera: ImageVector by icon("Camera") {
        line("M13.997 4a2 2 0 0 1 1.76 1.05l.486.9A2 2 0 0 0 18.003 7H20a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2h1.997a2 2 0 0 0 1.759-1.048l.489-.904A2 2 0 0 1 10.004 4z")
        line("M9 13a3 3 0 1 0 6 0a3 3 0 1 0 -6 0z")
    }
    val Image: ImageVector by icon("Image") {
        line("M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-14a2 2 0 0 1 2 -2z")
        line("M7 9a2 2 0 1 0 4 0a2 2 0 1 0 -4 0z")
        line("m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21")
    }
    val Search: ImageVector by icon("Search") {
        line("m21 21-4.34-4.34")
        line("M3 11a8 8 0 1 0 16 0a8 8 0 1 0 -16 0z")
    }
    val Filter: ImageVector by icon("Filter") {
        line("M2 5h20")
        line("M6 12h12")
        line("M9 19h6")
    }
    val Refresh: ImageVector by icon("Refresh") {
        line("M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8")
        line("M21 3v5h-5")
        line("M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16")
        line("M8 16H3v5")
    }
    val Open: ImageVector by icon("Open") {
        line("M15 3h6v6")
        line("M10 14 21 3")
        line("M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6")
    }
    val Copy: ImageVector by icon("Copy") {
        line("M10 8h10a2 2 0 0 1 2 2v10a2 2 0 0 1 -2 2h-10a2 2 0 0 1 -2 -2v-10a2 2 0 0 1 2 -2z")
        line("M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2")
    }
    val Note: ImageVector by icon("Note") {
        line("M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z")
        line("M14 2v5a1 1 0 0 0 1 1h5")
        line("M10 9H8")
        line("M16 13H8")
        line("M16 17H8")
    }
    val Trophy: ImageVector by icon("Trophy") {
        line("M10 14.66V17a1 1 0 0 1-1 1 2 2 0 0 0-2 2v2")
        line("M14 14.66V17a1 1 0 0 0 1 1 2 2 0 0 1 2 2v2")
        line("M17.916 10H19.5A2.5 2.5 0 0 0 22 7.5V5a1 1 0 0 0-1-1h-3")
        line("M4 22h16")
        line("M6 9a6 6 0 0 0 12 0V3a1 1 0 0 0-1-1H7a1 1 0 0 0-1 1z")
        line("M6.084 10H4.5A2.5 2.5 0 0 1 2 7.5V5a1 1 0 0 1 1-1h3")
    }
    val Medal: ImageVector by icon("Medal") {
        line("M7.21 15 2.66 7.14a2 2 0 0 1 .13-2.2L4.4 2.8A2 2 0 0 1 6 2h12a2 2 0 0 1 1.6.8l1.6 2.14a2 2 0 0 1 .14 2.2L16.79 15")
        line("M11 12 5.12 2.2")
        line("m13 12 5.88-9.8")
        line("M8 7h8")
        line("M7 17a5 5 0 1 0 10 0a5 5 0 1 0 -10 0z")
        line("M12 18v-2h-.5")
    }
    val Award: ImageVector by icon("Award") {
        line("m15.477 12.89 1.515 8.526a.5.5 0 0 1-.81.47l-3.58-2.687a1 1 0 0 0-1.197 0l-3.586 2.686a.5.5 0 0 1-.81-.469l1.514-8.526")
        line("M6 8a6 6 0 1 0 12 0a6 6 0 1 0 -12 0z")
    }
    val Star: ImageVector by icon("Star") {
        line("M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.12 2.12 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.12 2.12 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.12 2.12 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.12 2.12 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.12 2.12 0 0 0 1.597-1.16z")
    }
    val Calendar: ImageVector by icon("Calendar") {
        line("M8 2v3")
        line("M16 2v3")
        line("M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-14a2 2 0 0 1 2 -2z")
        line("M3 9h18")
    }
    val Clock: ImageVector by icon("Clock") {
        line("M2 12a10 10 0 1 0 20 0a10 10 0 1 0 -20 0z")
        line("M12 6v6l4 2")
    }
    val Bell: ImageVector by icon("Bell") {
        line("M10.268 21a2 2 0 0 0 3.464 0")
        line("M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326")
    }
    val Bluetooth: ImageVector by icon("Bluetooth") {
        line("m7 7 10 10-5 5V2l5 5L7 17")
    }
    val Watch: ImageVector by icon("Watch") {
        line("M12 10v2.2l1.6 1")
        line("m16.13 7.66-.81-4.05a2 2 0 0 0-2-1.61h-2.68a2 2 0 0 0-2 1.61l-.78 4.05")
        line("m7.88 16.36.8 4a2 2 0 0 0 2 1.61h2.72a2 2 0 0 0 2-1.61l.81-4.05")
        line("M6 12a6 6 0 1 0 12 0a6 6 0 1 0 -12 0z")
    }
    val Battery: ImageVector by icon("Battery") {
        line("M22 14v-4")
        line("M4 6h12a2 2 0 0 1 2 2v8a2 2 0 0 1 -2 2h-12a2 2 0 0 1 -2 -2v-8a2 2 0 0 1 2 -2z")
    }
    val Vibrate: ImageVector by icon("Vibrate") {
        line("m2 8 2 2-2 2 2 2-2 2")
        line("m22 8-2 2 2 2-2 2 2 2")
        line("M10 5h4a2 2 0 0 1 2 2v10a2 2 0 0 1 -2 2h-4a2 2 0 0 1 -2 -2v-10a2 2 0 0 1 2 -2z")
    }
    val Phone: ImageVector by icon("Phone") {
        line("M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1 -2 2h-8a2 2 0 0 1 -2 -2v-16a2 2 0 0 1 2 -2z")
        line("M12 18h.01")
    }
    val Moon: ImageVector by icon("Moon") {
        line("M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401")
    }
    val Sun: ImageVector by icon("Sun") {
        line("M8 12a4 4 0 1 0 8 0a4 4 0 1 0 -8 0z")
        line("M12 2v2")
        line("M12 20v2")
        line("m4.93 4.93 1.41 1.41")
        line("m17.66 17.66 1.41 1.41")
        line("M2 12h2")
        line("M20 12h2")
        line("m6.34 17.66-1.41 1.41")
        line("m19.07 4.93-1.41 1.41")
    }
    val Sliders: ImageVector by icon("Sliders") {
        line("M12 6a2 2 0 1 0 4 0a2 2 0 1 0 -4 0")
        line("M4 6l8 0")
        line("M16 6l4 0")
        line("M6 12a2 2 0 1 0 4 0a2 2 0 1 0 -4 0")
        line("M4 12l2 0")
        line("M10 12l10 0")
        line("M15 18a2 2 0 1 0 4 0a2 2 0 1 0 -4 0")
        line("M4 18l11 0")
        line("M19 18l1 0")
    }
    val ShieldCheck: ImageVector by icon("ShieldCheck") {
        line("M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z")
        line("m9 12 2 2 4-4")
    }
    val EyeOff: ImageVector by icon("EyeOff") {
        line("M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.8 10.8 0 0 1-1.444 2.49")
        line("M14.084 14.158a3 3 0 0 1-4.242-4.242")
        line("M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143")
        line("m2 2 20 20")
    }
    val Database: ImageVector by icon("Database") {
        line("M3 5a9 3 0 1 0 18 0a9 3 0 1 0 -18 0z")
        line("M3 5v14a9 3 0 0 0 18 0V5")
        line("M3 12a9 3 0 0 0 18 0")
    }
    val Info: ImageVector by icon("Info") {
        line("M2 12a10 10 0 1 0 20 0a10 10 0 1 0 -20 0z")
        line("M12 16v-4")
        line("M12 8h.01")
    }
    val Warning: ImageVector by icon("Warning") {
        line("m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3")
        line("M12 9v4")
        line("M12 17h.01")
    }
    val Help: ImageVector by icon("Help") {
        line("M2 12a10 10 0 1 0 20 0a10 10 0 1 0 -20 0z")
        line("M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5")
        line("M12 17h.01")
    }
    val Scale: ImageVector by icon("Scale") {
        line("M9 5a3 3 0 1 0 6 0a3 3 0 1 0 -6 0z")
        line("M6.5 8a2 2 0 0 0-1.905 1.46L2.1 18.5A2 2 0 0 0 4 21h16a2 2 0 0 0 1.925-2.54L19.4 9.5A2 2 0 0 0 17.48 8Z")
    }
    val Ruler: ImageVector by icon("Ruler") {
        line("M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z")
        line("m14.5 12.5 2-2")
        line("m11.5 9.5 2-2")
        line("m8.5 6.5 2-2")
        line("m17.5 15.5 2-2")
    }
    val Cake: ImageVector by icon("Cake") {
        line("M20 21v-8a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8")
        line("M4 16s.5-1 2-1 2.5 2 4 2 2.5-2 4-2 2.5 2 4 2 2-1 2-1")
        line("M2 21h20")
        line("M7 8v3")
        line("M12 8v3")
        line("M17 8v3")
        line("M7 4h.01")
        line("M12 4h.01")
        line("M17 4h.01")
    }
    val Lightbulb: ImageVector by icon("Lightbulb") {
        line("M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5")
        line("M9 18h6")
        line("M10 22h4")
    }
    val Barometer: ImageVector by icon("Barometer") {
        line("m12 14 4-4")
        line("M3.34 19a10 10 0 1 1 17.32 0")
    }
}

private fun icon(name: String, build: ImageVector.Builder.() -> Unit): Lazy<ImageVector> =
    lazy(LazyThreadSafetyMode.PUBLICATION) { ImageVector.Builder(name, 24.dp, 24.dp, 24f, 24f).apply(build).build() }

private val ink = SolidColor(Color.Black)

private fun ImageVector.Builder.line(path: String, width: Float = 1.75f) {
    addPath(addPathNodes(path), stroke = ink, strokeLineWidth = width, strokeLineCap = StrokeCap.Round, strokeLineJoin = StrokeJoin.Round)
}

private fun ImageVector.Builder.fill(path: String) {
    addPath(addPathNodes(path), fill = ink)
}

private fun ImageVector.Builder.fillEvenOdd(path: String) {
    addPath(addPathNodes(path), pathFillType = PathFillType.EvenOdd, fill = ink)
}
