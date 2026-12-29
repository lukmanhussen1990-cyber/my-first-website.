package com.imranrunner.core.export

import com.imranrunner.core.model.TrackPoint

/** Hides where a run starts and ends, which for most people is their front door. */
object RoutePrivacy {
    /**
     * Drops every point within [radiusM] of the start and of the finish, wherever on the route it lies,
     * so passing home again halfway does not give it away.
     */
    fun trim(points: List<TrackPoint>, radiusM: Double): List<TrackPoint> {
        if (radiusM <= 0 || points.size < 2) return points
        val first = points.first()
        val last = points.last()
        fun near(p: TrackPoint, q: TrackPoint) =
            com.imranrunner.core.geo.Geodesy.distance(p.latitude, p.longitude, q.latitude, q.longitude) <= radiusM
        val out = ArrayList<TrackPoint>(points.size)
        var segment = -1
        var lastKept = -2
        points.forEachIndexed { i, p ->
            if (near(p, first) || near(p, last)) return@forEachIndexed
            // A hole must not be bridged by a line that points straight at the hidden place.
            if (lastKept != i - 1 || points[lastKept].segment != p.segment) segment++
            lastKept = i
            out += p.copy(segment = segment)
        }
        return out
    }
}
