package com.imranrunner.core.sensor

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SensorTest {
    private fun bytes(vararg v: Int) = ByteArray(v.size) { v[it].toByte() }

    @Test
    fun `heart rate packets of real straps`() {
        // Polar H10: 8-bit value, contact detected, one RR interval of 1024/1024 s.
        assertEquals(HeartRateMeasurement(72, true, listOf(1_000)), HeartRateMeasurement.parse(bytes(0x16, 72, 0x00, 0x04)))
        // Watch: 8-bit value, no contact feature.
        assertEquals(HeartRateMeasurement(155, null, emptyList()), HeartRateMeasurement.parse(bytes(0x00, 155)))
        // 16-bit value with energy expended and two RR intervals.
        assertEquals(HeartRateMeasurement(180, null, listOf(333, 342)), HeartRateMeasurement.parse(bytes(0x19, 180, 0, 5, 0, 0x55, 0x01, 0x5E, 0x01)))
        // Supported, but the strap has slipped.
        assertEquals(false, HeartRateMeasurement.parse(bytes(0x04, 0))?.hasContact)
    }

    @Test
    fun `broken packets are refused`() {
        assertNull(HeartRateMeasurement.parse(bytes()))
        assertNull(HeartRateMeasurement.parse(bytes(0x00)))
        assertNull(HeartRateMeasurement.parse(bytes(0x01, 80)))
        assertEquals("a cut-off RR value is ignored", emptyList<Int>(), HeartRateMeasurement.parse(bytes(0x10, 80, 0x55))?.rrIntervalsMs)
    }

    @Test
    fun `geoid separation comes from GGA sentences`() {
        assertEquals(-54.2, NmeaGeoid.separation("\$GNGGA,012530.00,2347.6220,N,09024.3960,E,1,18,0.7,12.4,M,-54.2,M,,*67")!!, 1e-9)
        assertEquals("no checksum is allowed", 46.9, NmeaGeoid.separation("\$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,")!!, 1e-9)
        assertEquals(46.9, NmeaGeoid.separation("\$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47\r\n")!!, 1e-9)
        assertNull("bad checksum", NmeaGeoid.separation("\$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*48"))
        assertNull("no fix", NmeaGeoid.separation("\$GPGGA,123519,,,,,0,00,99.99,,,,,,*45"))
        assertNull(NmeaGeoid.separation("\$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A"))
        assertNull(NmeaGeoid.separation(""))
    }
}
