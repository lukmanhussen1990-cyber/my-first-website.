package com.imranrunner.core.export

import com.imranrunner.core.geo.Geodesy
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.TrackPoint
import com.imranrunner.core.tracking.EngineEvent
import com.imranrunner.core.tracking.GpsModel
import com.imranrunner.core.tracking.Route
import com.imranrunner.core.tracking.simulate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.w3c.dom.Element
import java.time.LocalDateTime
import javax.xml.parsers.DocumentBuilderFactory

class ExportTest {
    private val points = simulate(Route.parkLoop(1_200.0, 3.0).stand(20).run(300.0, 3.0), GpsModel.OPEN_SKY, 3)
        .events.filterIsInstance<EngineEvent.PointRecorded>().map { it.point }
        .mapIndexed { i, p -> p.copy(heartRate = 140 + i % 20, cadence = 168, segment = if (i > 200) 1 else 0) }

    private fun gpx(title: String, points: List<TrackPoint>, notes: String = "") = buildString { Gpx.write(this, title, ActivityType.RUN, points.firstOrNull()?.timeMs ?: 0, points, notes) }

    @Test
    fun `GPX is valid XML that carries the whole route`() {
        val doc = DocumentBuilderFactory.newInstance().apply { isNamespaceAware = true }.newDocumentBuilder().parse(gpx("Tom & Jerry <5k> \u0007", points, "wind \"NW\"").byteInputStream())
        assertEquals("Tom & Jerry <5k> ", doc.getElementsByTagName("name").item(1).textContent)
        assertEquals(2, doc.getElementsByTagName("trkseg").length)
        val nodes = doc.getElementsByTagName("trkpt")
        assertEquals(points.size, nodes.length)
        val last = nodes.item(nodes.length - 1) as Element
        assertEquals(points.last().latitude, last.getAttribute("lat").toDouble(), 1e-7)
        assertEquals(points.last().longitude, last.getAttribute("lon").toDouble(), 1e-7)
        assertEquals(points.last().timeMs, java.time.Instant.parse(last.getElementsByTagName("time").item(0).textContent).toEpochMilli())
        assertEquals("84", last.getElementsByTagName("gpxtpx:cad").item(0).textContent)
        val measured = (1 until nodes.length).sumOf { i ->
            val a = nodes.item(i - 1) as Element
            val b = nodes.item(i) as Element
            Geodesy.distance(a.getAttribute("lat").toDouble(), a.getAttribute("lon").toDouble(), b.getAttribute("lat").toDouble(), b.getAttribute("lon").toDouble())
        }
        assertEquals("another app measures the same run", points.last().distanceM, measured, 25.0)
    }

    @Test
    fun `an indoor or empty activity still exports`() {
        assertNotNull(DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(gpx("Empty", emptyList()).byteInputStream()))
    }

    @Test
    fun `file names are safe`() {
        val at = LocalDateTime.of(2026, 12, 29, 7, 24)
        assertEquals("2026-12-29_0724_Morning_run.gpx", Gpx.fileName("Morning run", at))
        assertEquals("2026-12-29_0724_etc_passwd.gpx", Gpx.fileName("../../etc/passwd", at))
        assertTrue("other scripts keep their letters", Gpx.fileName("ঢাকা রান", at).contains("ঢ"))
        assertEquals("2026-12-29_0724.gpx", Gpx.fileName("🏃", at))
    }

    @Test
    fun `privacy zone hides both ends and every pass in between`() {
        val out = Route.straight(1_500.0, 3.0)
        val loop = Route().run(600.0, 3.0).turn(180.0).run(600.0, 3.0).run(500.0, 3.0)
        for (route in listOf(out, loop)) {
            val all = simulate(route, GpsModel.OPEN_SKY, 1).events.filterIsInstance<EngineEvent.PointRecorded>().map { it.point }
            val kept = RoutePrivacy.trim(all, 200.0)
            assertTrue(kept.isNotEmpty() && kept.size < all.size)
            for (end in listOf(all.first(), all.last())) {
                assertTrue(kept.all { Geodesy.distance(it.latitude, it.longitude, end.latitude, end.longitude) > 200 })
            }
            // No line may cross the hidden circle.
            kept.zipWithNext().filter { (a, b) -> a.segment == b.segment }.forEach { (a, b) -> assertTrue(Geodesy.distance(a.latitude, a.longitude, b.latitude, b.longitude) < 40) }
        }
        assertTrue("a run that never leaves the zone shows nothing", RoutePrivacy.trim(points.take(20), 200.0).isEmpty())
        assertEquals(points, RoutePrivacy.trim(points, 0.0))
    }

    @Test
    fun `backup restores every value`() {
        val activity = BackupActivity("u-1", ActivityType.WALK, "Title", "Notes", 1, 2, 21_600, 1_500.0, 500_000, 520_000, steps = 1_700, track = BackupTrack.of(points))
        val json = BackupJson.json.encodeToString(BackupActivity.serializer(), activity)
        val back = BackupJson.json.decodeFromString(BackupActivity.serializer(), json)
        assertEquals(activity, back)
        val restored = back.track.toPoints()
        points.zip(restored).forEach { (a, b) ->
            assertEquals(a.latitude, b.latitude, 1e-7)
            assertEquals(a.distanceM, b.distanceM, 0.01)
            assertEquals(a.altitudeM ?: 0.0, b.altitudeM ?: 0.0, 0.06)
            assertTrue(a.timeMs == b.timeMs && a.movingMs == b.movingMs && a.heartRate == b.heartRate && a.segment == b.segment)
        }
        assertTrue("${json.length / points.size} bytes per point", json.length / points.size < 90)
    }

    @Test
    fun `foreign, newer and damaged backups are refused`() {
        val good = BackupManifest(createdAtMs = 1, appVersion = "1.0", activityCount = 2)
        assertNull(good.problem())
        assertNotNull(good.copy(format = "other").problem())
        assertNotNull(good.copy(version = 2).problem())
        val damaged = BackupTrack.of(points).let { it.copy(heartRate = it.heartRate.drop(1)) }
        assertTrue(runCatching { damaged.toPoints() }.exceptionOrNull() is IllegalArgumentException)
    }

    @Test
    fun `CSV cannot smuggle a formula into a spreadsheet`() {
        val row = ActivitiesCsv.row("2026-12-29T07:24+06:00", ActivityType.RUN, "=HYPERLINK(\"x\")", 5_000.0, 1_500_000, 1_510_000, 380.0, 12.0, 4.1, null, 4_200, "a, \"b\"\nc")
        assertTrue(row.contains("\"'=HYPERLINK(\"\"x\"\")\""))
        assertTrue(row.endsWith("\"a, \"\"b\"\"\nc\""))
        assertFalse(row.contains("null"))
        assertEquals(12, ActivitiesCsv.HEADER.split(',').size)
    }
}
