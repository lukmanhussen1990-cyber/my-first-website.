package com.imranrunner.core.sensor

/** The standard Bluetooth Heart Rate Measurement characteristic (0x2A37). */
data class HeartRateMeasurement(
    val bpm: Int,
    /** False when the strap says it has lost skin contact; null when it cannot tell. */
    val hasContact: Boolean?,
    /** Milliseconds between beats, when the sensor sends them. */
    val rrIntervalsMs: List<Int>,
) {
    companion object {
        /** Returns null for a truncated or empty packet. */
        fun parse(data: ByteArray): HeartRateMeasurement? {
            if (data.size < 2) return null
            val flags = data[0].toInt()
            var i = 1
            fun u8() = data[i++].toInt() and 0xFF
            fun u16() = u8() or (u8() shl 8)
            val wide = flags and 0x01 != 0
            if (wide && data.size < 3) return null
            val bpm = if (wide) u16() else u8()
            val contact = if (flags and 0x04 != 0) flags and 0x02 != 0 else null
            if (flags and 0x08 != 0) i += 2
            val rr = ArrayList<Int>()
            if (flags and 0x10 != 0) while (i + 1 < data.size) rr += (u16() * 1_000 + 512) / 1_024
            return HeartRateMeasurement(bpm, contact, rr)
        }
    }
}
