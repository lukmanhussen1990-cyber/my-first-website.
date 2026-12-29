package com.imranrunner.core.geo

import kotlin.math.PI
import kotlin.math.atan
import kotlin.math.exp
import kotlin.math.floor
import kotlin.math.ln
import kotlin.math.log2
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.tan

data class GeoBounds(val south: Double, val west: Double, val north: Double, val east: Double) {
    val center: GeoPoint get() = GeoPoint((south + north) / 2, (west + east) / 2)

    companion object {
        fun of(points: Iterable<GeoPoint>): GeoBounds? {
            var s = Double.MAX_VALUE
            var w = Double.MAX_VALUE
            var n = -Double.MAX_VALUE
            var e = -Double.MAX_VALUE
            var any = false
            for (p in points) {
                any = true
                s = min(s, p.latitude)
                n = max(n, p.latitude)
                w = min(w, p.longitude)
                e = max(e, p.longitude)
            }
            return if (any) GeoBounds(s, w, n, e) else null
        }
    }
}

/** Web-Mercator maths shared by the live map, route thumbnails and the share image. */
object Mercator {
    /** MapLibre's world is 512 px wide at zoom 0. */
    const val TILE_SIZE = 512.0
    private const val EARTH_CIRCUMFERENCE_M = 40_075_016.686

    fun x(longitude: Double): Double = (longitude + 180) / 360

    fun y(latitude: Double): Double {
        val phi = latitude.coerceIn(-85.0511, 85.0511) * PI / 180
        return (1 - ln(tan(PI / 4 + phi / 2)) / PI) / 2
    }

    fun latitude(y: Double): Double = (2 * atan(exp(PI * (1 - 2 * y))) - PI / 2) * 180 / PI
    fun longitude(x: Double): Double = x * 360 - 180

    /** Ground metres covered by one density-independent pixel. */
    fun metersPerPixel(latitude: Double, zoom: Double): Double =
        EARTH_CIRCUMFERENCE_M * kotlin.math.cos(latitude * PI / 180) / (TILE_SIZE * 2.0.pow(zoom))
}

/** A camera that shows a whole route inside a viewport, and the projection that goes with it. */
data class RouteCamera(val center: GeoPoint, val zoom: Double, val width: Double, val height: Double) {
    private val worldSize = Mercator.TILE_SIZE * 2.0.pow(zoom)
    private val cx = Mercator.x(center.longitude) * worldSize
    private val cy = Mercator.y(center.latitude) * worldSize

    fun screenX(p: GeoPoint): Double = Mercator.x(p.longitude) * worldSize - cx + width / 2
    fun screenY(p: GeoPoint): Double = Mercator.y(p.latitude) * worldSize - cy + height / 2

    companion object {
        /** Short or stationary routes would otherwise zoom in on GPS noise. */
        private const val MAX_ZOOM = 16.5

        fun fit(bounds: GeoBounds, width: Double, height: Double, padding: Double, maxZoom: Double = MAX_ZOOM): RouteCamera {
            val x0 = Mercator.x(bounds.west)
            val x1 = Mercator.x(bounds.east)
            val y0 = Mercator.y(bounds.north)
            val y1 = Mercator.y(bounds.south)
            val w = max(1.0, width - 2 * padding)
            val h = max(1.0, height - 2 * padding)
            val spanX = max(x1 - x0, 1e-12)
            val spanY = max(y1 - y0, 1e-12)
            val zoom = min(log2(w / (spanX * Mercator.TILE_SIZE)), log2(h / (spanY * Mercator.TILE_SIZE)))
            val center = GeoPoint(Mercator.latitude((y0 + y1) / 2), Mercator.longitude((x0 + x1) / 2))
            return RouteCamera(center, zoom.coerceIn(0.0, maxZoom), width, height)
        }
    }
}

/** The "0 · 1 km · 2 km" ruler drawn on the map. */
data class ScaleBar(val totalMeters: Double, val widthDp: Double, val middleLabel: String, val endLabel: String) {
    companion object {
        private val steps = doubleArrayOf(1.0, 2.0, 5.0)

        /** Picks the largest round distance that fits in [maxWidthDp]. */
        fun fit(metersPerDp: Double, maxWidthDp: Double, metric: Boolean): ScaleBar? {
            if (!metersPerDp.isFinite() || metersPerDp <= 0) return null
            val available = metersPerDp * maxWidthDp
            val unit = when {
                metric -> 1.0
                available >= 0.2 * MILE -> MILE
                else -> FOOT
            }
            val nice = niceBelow(available / unit)
            val meters = nice * unit
            fun label(value: Double): String = when {
                metric && meters >= 1_000 -> "${trim(value / 1_000)} km"
                metric -> "${trim(value)} m"
                unit == MILE -> "${trim(value)} mi"
                else -> "${trim(value)} ft"
            }
            return ScaleBar(meters, meters / metersPerDp, label(nice / 2), label(nice))
        }

        private fun niceBelow(value: Double): Double {
            val magnitude = 10.0.pow(floor(kotlin.math.log10(value)))
            return steps.last { it * magnitude <= value * (1 + 1e-9) } * magnitude
        }

        private fun trim(v: Double): String {
            val r = Math.round(v * 1_000) / 1_000.0
            return if (r == floor(r)) r.toLong().toString() else r.toString()
        }

        private const val MILE = 1_609.344
        private const val FOOT = 0.3048
    }
}
