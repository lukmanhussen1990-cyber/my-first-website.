package com.imranrunner.core.geo

import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.roundToInt

/** Google's encoded-polyline format (precision 5), used to keep a small route preview per run. */
object PolylineCodec {
    fun encode(points: List<GeoPoint>): String = buildString {
        var lastLat = 0
        var lastLon = 0
        for (p in points) {
            val lat = (p.latitude * 1e5).roundToInt()
            val lon = (p.longitude * 1e5).roundToInt()
            appendValue(lat - lastLat)
            appendValue(lon - lastLon)
            lastLat = lat
            lastLon = lon
        }
    }

    /** Returns the points that could be read; a damaged tail is dropped instead of throwing. */
    fun decode(encoded: String): List<GeoPoint> {
        val out = ArrayList<GeoPoint>(encoded.length / 4)
        var i = 0
        var lat = 0
        var lon = 0
        while (i < encoded.length) {
            val a = readValue(encoded, i) ?: break
            val b = readValue(encoded, a.second) ?: break
            lat += a.first
            lon += b.first
            i = b.second
            out += GeoPoint(lat / 1e5, lon / 1e5)
        }
        return out
    }

    /** Several disconnected segments, joined with a space, which never occurs inside a polyline. */
    fun encodeSegments(segments: List<List<GeoPoint>>): String = segments.filter { it.isNotEmpty() }.joinToString(" ") { encode(it) }

    fun decodeSegments(encoded: String): List<List<GeoPoint>> =
        encoded.split(' ').filter { it.isNotEmpty() }.map { decode(it) }.filter { it.isNotEmpty() }

    private fun StringBuilder.appendValue(value: Int) {
        var v = if (value < 0) (value shl 1).inv() else value shl 1
        while (v >= 0x20) {
            append(((0x20 or (v and 0x1f)) + 63).toChar())
            v = v shr 5
        }
        append((v + 63).toChar())
    }

    private fun readValue(s: String, start: Int): Pair<Int, Int>? {
        var i = start
        var shift = 0
        var result = 0
        while (i < s.length) {
            val b = s[i++].code - 63
            if (b < 0) return null
            result = result or ((b and 0x1f) shl shift)
            shift += 5
            if (b < 0x20) return (if (result and 1 != 0) (result shr 1).inv() else result shr 1) to i
            if (shift > 30) return null
        }
        return null
    }
}

/** Douglas–Peucker simplification, iterative so that a marathon cannot overflow the stack. */
object PathSimplifier {
    fun simplify(points: List<GeoPoint>, toleranceM: Double): List<GeoPoint> {
        if (points.size < 3) return points
        val frame = LocalFrame(points[0].latitude, points[0].longitude)
        val x = DoubleArray(points.size) { frame.east(points[it].longitude) }
        val y = DoubleArray(points.size) { frame.north(points[it].latitude) }
        val keep = BooleanArray(points.size)
        keep[0] = true
        keep[points.lastIndex] = true
        val stack = ArrayDeque<IntArray>()
        stack.addLast(intArrayOf(0, points.lastIndex))
        while (stack.isNotEmpty()) {
            val (from, to) = stack.removeLast()
            var worst = -1
            var worstDistance = toleranceM
            for (i in from + 1 until to) {
                val d = distanceToSegment(x[i], y[i], x[from], y[from], x[to], y[to])
                if (d > worstDistance) {
                    worst = i
                    worstDistance = d
                }
            }
            if (worst >= 0) {
                keep[worst] = true
                stack.addLast(intArrayOf(from, worst))
                stack.addLast(intArrayOf(worst, to))
            }
        }
        return points.filterIndexed { i, _ -> keep[i] }
    }

    private fun distanceToSegment(px: Double, py: Double, ax: Double, ay: Double, bx: Double, by: Double): Double {
        val dx = bx - ax
        val dy = by - ay
        val lengthSq = dx * dx + dy * dy
        if (abs(lengthSq) < 1e-9) return hypot(px - ax, py - ay)
        val t = (((px - ax) * dx + (py - ay) * dy) / lengthSq).coerceIn(0.0, 1.0)
        return hypot(px - (ax + t * dx), py - (ay + t * dy))
    }
}
