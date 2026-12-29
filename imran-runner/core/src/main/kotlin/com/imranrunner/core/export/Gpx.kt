package com.imranrunner.core.export

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.TrackPoint
import java.time.Instant
import java.util.Locale

/** GPX 1.1 with Garmin's heart-rate and cadence extension, which Strava, Garmin and others import. */
object Gpx {
    fun write(out: Appendable, title: String, type: ActivityType, startedAtMs: Long, points: List<TrackPoint>, notes: String = "") {
        out.append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n")
        out.append(
            "<gpx version=\"1.1\" creator=\"IMRAN RUNNER\" xmlns=\"http://www.topografix.com/GPX/1/1\"" +
                " xmlns:gpxtpx=\"http://www.garmin.com/xmlschemas/TrackPointExtension/v1\"" +
                " xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\"" +
                " xsi:schemaLocation=\"http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd" +
                " http://www.garmin.com/xmlschemas/TrackPointExtension/v1 http://www.garmin.com/xmlschemas/TrackPointExtensionv1.xsd\">\n",
        )
        out.append(" <metadata>\n  <name>").append(escape(title)).append("</name>\n  <time>").append(time(startedAtMs)).append("</time>\n </metadata>\n")
        out.append(" <trk>\n  <name>").append(escape(title)).append("</name>\n")
        if (notes.isNotBlank()) out.append("  <desc>").append(escape(notes)).append("</desc>\n")
        out.append("  <type>").append(
            when (type) {
                ActivityType.RUN -> "running"
                ActivityType.WALK -> "walking"
                ActivityType.CYCLE -> "cycling"
            },
        ).append("</type>\n")
        var segment: Int? = null
        for (p in points) {
            if (p.segment != segment) {
                if (segment != null) out.append("  </trkseg>\n")
                out.append("  <trkseg>\n")
                segment = p.segment
            }
            out.append(String.format(Locale.US, "   <trkpt lat=\"%.7f\" lon=\"%.7f\">", p.latitude, p.longitude))
            p.altitudeM?.let { out.append(String.format(Locale.US, "<ele>%.1f</ele>", it)) }
            out.append("<time>").append(time(p.timeMs)).append("</time>")
            if (p.heartRate != null || p.cadence != null) {
                out.append("<extensions><gpxtpx:TrackPointExtension>")
                p.heartRate?.let { out.append("<gpxtpx:hr>").append(it.toString()).append("</gpxtpx:hr>") }
                // The extension counts strides of one leg; the app counts every step.
                p.cadence?.let { out.append("<gpxtpx:cad>").append((it / 2).toString()).append("</gpxtpx:cad>") }
                out.append("</gpxtpx:TrackPointExtension></extensions>")
            }
            out.append("</trkpt>\n")
        }
        if (segment != null) out.append("  </trkseg>\n")
        out.append(" </trk>\n</gpx>\n")
    }

    /** "2026-12-29_0724_Morning_run.gpx": safe on every file system. */
    fun fileName(title: String, startedAt: java.time.LocalDateTime, extension: String = "gpx"): String {
        val stamp = java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd_HHmm", Locale.US).format(startedAt)
        val clean = title.trim().replace(Regex("[^\\p{L}\\p{N}]+"), "_").trim('_').take(40)
        return if (clean.isEmpty()) "$stamp.$extension" else "${stamp}_$clean.$extension"
    }

    private fun time(ms: Long): String = Instant.ofEpochMilli(ms).toString()

    private fun escape(text: String): String = buildString(text.length) {
        for (c in text) when {
            c == '&' -> append("&amp;")
            c == '<' -> append("&lt;")
            c == '>' -> append("&gt;")
            c == '"' -> append("&quot;")
            // Control characters are illegal in XML 1.0 even when escaped.
            c < ' ' && c != '\n' && c != '\t' -> Unit
            else -> append(c)
        }
    }
}
