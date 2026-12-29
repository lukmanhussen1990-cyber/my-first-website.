package com.imranrunner.core.sensor

/**
 * GPS measures height above a smooth ellipsoid, which can differ from sea level by up to 100 m
 * (about −55 m in Dhaka). The receiver's own GGA sentence carries that difference.
 */
object NmeaGeoid {
    /** Height of sea level above the ellipsoid, metres, or null when this sentence does not say. */
    fun separation(sentence: String): Double? {
        val body = sentence.trim()
        if (!body.startsWith("$") || body.length < 6 || body.substring(3, 6) != "GGA") return null
        val star = body.indexOf('*')
        if (star > 0) {
            val expected = body.substring(star + 1).take(2).toIntOrNull(16) ?: return null
            if (body.substring(1, star).fold(0) { sum, c -> sum xor c.code } != expected) return null
        }
        val f = (if (star > 0) body.substring(0, star) else body).split(',')
        if (f.size < 13 || f[6].isEmpty() || f[6] == "0") return null
        return f[11].toDoubleOrNull()?.takeIf { f[12] == "M" && it in -120.0..100.0 }
    }
}
