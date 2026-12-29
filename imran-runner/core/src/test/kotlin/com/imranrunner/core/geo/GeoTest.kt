package com.imranrunner.core.geo

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Random
import kotlin.math.abs

class GeoTest {
    @Test
    fun `distances agree with published geodesic lengths`() {
        // One degree of latitude and longitude on WGS-84 (values from the NGA length-of-degree tables).
        assertEquals(110_574.0, Geodesy.distance(0.0, 0.0, 0.5, 0.0) * 2, 2.0)
        assertEquals(111_320.0, Geodesy.distance(0.0, 0.0, 0.0, 0.5) * 2, 2.0)
        assertEquals(111_132.0 / 100, Geodesy.distance(44.995, 7.0, 45.005, 7.0), 0.05)
        assertEquals(78_847.0 / 100, Geodesy.distance(45.0, 7.0, 45.0, 7.01), 0.05)
        assertEquals("across the date line", 2_226.4, Geodesy.distance(0.0, 179.99, 0.0, -179.99), 1.0)
        // Dhaka to Chittagong, a long hop that uses the great circle.
        assertEquals(216_000.0, Geodesy.distance(23.8103, 90.4125, 22.3569, 91.7832), 3_000.0)
    }

    @Test
    fun `bearings and validity`() {
        assertEquals(0.0, Geodesy.bearing(23.0, 90.0, 23.01, 90.0), 1e-6)
        assertEquals(90.0, Geodesy.bearing(23.0, 90.0, 23.0, 90.01), 1e-6)
        assertEquals(225.0, Geodesy.bearing(0.0, 0.0, -0.01, -0.01), 0.3)
        assertTrue(!Geodesy.isValid(Double.NaN, 0.0) && !Geodesy.isValid(91.0, 0.0) && Geodesy.isValid(23.0, 90.0))
    }

    @Test
    fun `polylines survive the round trip`() {
        // The example in Google's format documentation.
        val known = listOf(GeoPoint(38.5, -120.2), GeoPoint(40.7, -120.95), GeoPoint(43.252, -126.453))
        assertEquals("_p~iF~ps|U_ulLnnqC_mqNvxq`@", PolylineCodec.encode(known))
        assertEquals(known, PolylineCodec.decode("_p~iF~ps|U_ulLnnqC_mqNvxq`@"))
        val r = Random(1)
        val many = List(500) { GeoPoint(23.7 + r.nextInt(10_000) / 1e5, 90.4 + r.nextInt(10_000) / 1e5) }
        val back = PolylineCodec.decodeSegments(PolylineCodec.encodeSegments(listOf(many, many.reversed(), emptyList())))
        assertEquals(2, back.size)
        assertTrue(back[0].zip(many).all { (a, b) -> abs(a.latitude - b.latitude) < 1e-9 && abs(a.longitude - b.longitude) < 1e-9 })
        assertTrue("damaged text does not crash", PolylineCodec.decode("_p~iF~ps|U_ulL").size == 1 && PolylineCodec.decode("\u0000\u0001").isEmpty())
    }

    @Test
    fun `simplifying keeps the shape`() {
        val frame = LocalFrame(23.8, 90.4)
        val wavy = List(20_000) { GeoPoint(frame.latitude(it * 2.0), frame.longitude(40 * kotlin.math.sin(it / 60.0))) }
        val slim = PathSimplifier.simplify(wavy, 3.0)
        assertTrue("${slim.size}", slim.size in 100..2_500)
        assertEquals(wavy.first(), slim.first())
        assertEquals(wavy.last(), slim.last())
        assertTrue(slim.zipWithNext().sumOf { (a, b) -> Geodesy.distance(a, b) } > 0.985 * wavy.zipWithNext().sumOf { (a, b) -> Geodesy.distance(a, b) })
    }

    @Test
    fun `the camera shows the whole route`() {
        val points = listOf(GeoPoint(23.79, 90.39), GeoPoint(23.81, 90.40), GeoPoint(23.80, 90.42))
        val camera = RouteCamera.fit(GeoBounds.of(points)!!, 330.0, 200.0, 24.0)
        for (p in points) {
            assertTrue(camera.screenX(p) in 23.9..306.1)
            assertTrue(camera.screenY(p) in 23.9..176.1)
        }
        val one = RouteCamera.fit(GeoBounds.of(points.take(1))!!, 330.0, 200.0, 24.0)
        assertEquals(16.5, one.zoom, 0.0)
        assertEquals(165.0, one.screenX(points[0]), 1e-6)
        assertNull(GeoBounds.of(emptyList()))
        assertEquals(23.8, Mercator.latitude(Mercator.y(23.8)), 1e-9)
    }

    @Test
    fun `scale bar picks round lengths that fit`() {
        val a = ScaleBar.fit(20.0, 110.0, metric = true)!!
        assertEquals("1 km" to "2 km", a.middleLabel to a.endLabel)
        assertEquals(100.0, a.widthDp, 1e-9)
        assertEquals("250 m" to "500 m", ScaleBar.fit(5.0, 110.0, metric = true)!!.let { it.middleLabel to it.endLabel })
        assertEquals("0.5 mi" to "1 mi", ScaleBar.fit(20.0, 110.0, metric = false)!!.let { it.middleLabel to it.endLabel })
        assertEquals("ft", ScaleBar.fit(0.5, 110.0, metric = false)!!.endLabel.takeLast(2))
        for (z in 0..20) for (metric in listOf(true, false)) {
            val bar = ScaleBar.fit(Mercator.metersPerPixel(23.8, z.toDouble()), 120.0, metric)!!
            assertTrue("zoom $z", bar.widthDp in 45.0..120.01)
        }
        assertNull(ScaleBar.fit(0.0, 100.0, true))
        assertEquals(78_271.5, Mercator.metersPerPixel(0.0, 0.0), 0.1)
    }
}
