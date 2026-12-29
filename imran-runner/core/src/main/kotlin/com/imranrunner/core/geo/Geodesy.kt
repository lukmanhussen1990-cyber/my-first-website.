package com.imranrunner.core.geo

import kotlin.math.PI
import kotlin.math.asin
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

data class GeoPoint(val latitude: Double, val longitude: Double)

/** Distances on the WGS-84 ellipsoid, the datum GPS itself uses. */
object Geodesy {
    private const val SEMI_MAJOR_M = 6_378_137.0
    private const val ECCENTRICITY_SQ = 0.00669437999014
    private const val MEAN_RADIUS_M = 6_371_008.8
    private const val DEG = PI / 180.0

    /** Beyond this the flat-ellipsoid formula loses accuracy, so the great circle takes over. */
    private const val LOCAL_LIMIT_M = 100_000.0

    fun metersPerDegreeLatitude(latitude: Double): Double {
        val s = sin(latitude * DEG)
        val w = 1 - ECCENTRICITY_SQ * s * s
        return SEMI_MAJOR_M * (1 - ECCENTRICITY_SQ) / (w * sqrt(w)) * DEG
    }

    fun metersPerDegreeLongitude(latitude: Double): Double {
        val s = sin(latitude * DEG)
        return SEMI_MAJOR_M / sqrt(1 - ECCENTRICITY_SQ * s * s) * cos(latitude * DEG) * DEG
    }

    /**
     * Distance in metres. Uses the local radii of curvature at the mid-latitude, which agrees with
     * a full geodesic solution to better than 1 part in 100 000 at running distances. A spherical
     * formula would be off by up to 0.5 % depending on direction.
     */
    fun distance(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
        val mid = (lat1 + lat2) / 2
        val dy = (lat2 - lat1) * metersPerDegreeLatitude(mid)
        val dx = wrapLongitude(lon2 - lon1) * metersPerDegreeLongitude(mid)
        val local = sqrt(dx * dx + dy * dy)
        return if (local <= LOCAL_LIMIT_M) local else greatCircle(lat1, lon1, lat2, lon2)
    }

    fun distance(a: GeoPoint, b: GeoPoint): Double = distance(a.latitude, a.longitude, b.latitude, b.longitude)

    /** Initial bearing from the first point to the second, degrees clockwise from north. */
    fun bearing(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
        val mid = (lat1 + lat2) / 2
        val dy = (lat2 - lat1) * metersPerDegreeLatitude(mid)
        val dx = wrapLongitude(lon2 - lon1) * metersPerDegreeLongitude(mid)
        return (atan2(dx, dy) / DEG + 360.0) % 360.0
    }

    fun isValid(latitude: Double, longitude: Double): Boolean =
        latitude.isFinite() && longitude.isFinite() && latitude in -90.0..90.0 && longitude in -180.0..180.0

    internal fun wrapLongitude(delta: Double): Double = when {
        delta > 180 -> delta - 360
        delta < -180 -> delta + 360
        else -> delta
    }

    private fun greatCircle(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
        val sLat = sin((lat2 - lat1) * DEG / 2)
        val sLon = sin((lon2 - lon1) * DEG / 2)
        val h = sLat * sLat + cos(lat1 * DEG) * cos(lat2 * DEG) * sLon * sLon
        return 2 * MEAN_RADIUS_M * asin(sqrt(h.coerceIn(0.0, 1.0)))
    }
}

/** A flat east/north frame in metres around an origin; valid within a few kilometres of it. */
class LocalFrame(val originLatitude: Double, val originLongitude: Double) {
    private val mPerLat = Geodesy.metersPerDegreeLatitude(originLatitude)
    private val mPerLon = Geodesy.metersPerDegreeLongitude(originLatitude)

    fun east(longitude: Double): Double = Geodesy.wrapLongitude(longitude - originLongitude) * mPerLon
    fun north(latitude: Double): Double = (latitude - originLatitude) * mPerLat
    fun latitude(north: Double): Double = originLatitude + north / mPerLat
    fun longitude(east: Double): Double {
        val lon = originLongitude + east / mPerLon
        return if (lon > 180) lon - 360 else if (lon < -180) lon + 360 else lon
    }
}
