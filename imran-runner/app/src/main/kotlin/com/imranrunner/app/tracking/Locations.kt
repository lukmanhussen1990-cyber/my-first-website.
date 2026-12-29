package com.imranrunner.app.tracking

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Build
import android.os.Bundle
import android.os.Looper
import android.os.SystemClock
import android.provider.Settings
import com.imranrunner.app.model.GpsProblem
import com.imranrunner.core.model.LocationSample
import com.imranrunner.core.tracking.AccuracyMode

/** One way of getting positions out of a phone. */
interface LocationProvider {
    /** Delivers on [looper]. [onFailed] means this phone cannot provide positions this way. */
    fun start(mode: AccuracyMode, looper: Looper, onLocations: (List<Location>) -> Unit, onFailed: () -> Unit)
    fun stop()
}

/** The GPS receiver itself. Works on every phone, also without Google Play services. */
class PlatformLocationProvider(context: Context) : LocationProvider {
    private val manager = context.getSystemService(LocationManager::class.java)
    private var listener: LocationListener? = null

    @SuppressLint("MissingPermission")
    override fun start(mode: AccuracyMode, looper: Looper, onLocations: (List<Location>) -> Unit, onFailed: () -> Unit) {
        stop()
        // Written out because older Android versions call the methods that newer ones made optional.
        val l = object : LocationListener {
            override fun onLocationChanged(location: Location) = onLocations(listOf(location))
            override fun onProviderEnabled(provider: String) = Unit
            override fun onProviderDisabled(provider: String) = Unit
            @Deprecated("Called by Android 9 and older")
            override fun onStatusChanged(provider: String?, status: Int, extras: Bundle?) = Unit
        }
        listener = l
        try {
            manager.requestLocationUpdates(LocationManager.GPS_PROVIDER, mode.intervalMs, 0f, l, looper)
        } catch (_: SecurityException) {
            onFailed()
        } catch (_: IllegalArgumentException) {
            onFailed()
        }
    }

    override fun stop() {
        listener?.let(manager::removeUpdates)
        listener = null
    }
}

/**
 * Uses Google's fused provider where it exists and falls back to the GPS receiver, also when the
 * fused one stays silent although satellites are being received.
 */
class LocationSource(private val fused: LocationProvider?, private val platform: LocationProvider) {
    private var active: LocationProvider? = null
    private var mode = AccuracyMode.HIGH
    private var looper: Looper? = null
    private var deliver: ((List<Location>) -> Unit)? = null
    private var startedAt = 0L
    private var lastAt = 0L

    val isRunning: Boolean get() = active != null

    fun start(mode: AccuracyMode, looper: Looper, onLocations: (List<Location>) -> Unit) {
        if (active != null && mode == this.mode) return
        stop()
        this.mode = mode
        this.looper = looper
        deliver = onLocations
        use(fused ?: platform)
    }

    fun stop() {
        active?.stop()
        active = null
    }

    /** Asks again with the same settings, after location was switched off and on. */
    fun restart() {
        val p = active ?: return
        p.stop()
        use(p)
    }

    /** Called about once a second with the number of satellites in use. */
    fun checkAlive(satellitesUsed: Int?) {
        if (active !== fused || fused == null) return
        val silentFor = SystemClock.elapsedRealtime() - maxOf(startedAt, lastAt)
        if (silentFor > FUSED_PATIENCE_MS + mode.maxBatchDelayMs && (satellitesUsed ?: 0) >= 4) {
            fused.stop()
            use(platform)
        }
    }

    private fun use(provider: LocationProvider) {
        active = provider
        startedAt = SystemClock.elapsedRealtime()
        provider.start(
            mode, looper ?: return,
            onLocations = { fixes ->
                if (active === provider && fixes.isNotEmpty()) {
                    lastAt = SystemClock.elapsedRealtime()
                    deliver?.invoke(fixes)
                }
            },
            onFailed = { if (active === provider && provider !== platform) use(platform) },
        )
    }

    private companion object {
        const val FUSED_PATIENCE_MS = 20_000L
    }
}

/** What stands in the way of recording on this phone right now. */
class LocationAccess(private val context: Context) {
    private val manager = context.getSystemService(LocationManager::class.java)

    val hasFine: Boolean get() = granted(Manifest.permission.ACCESS_FINE_LOCATION)
    val hasCoarse: Boolean get() = granted(Manifest.permission.ACCESS_COARSE_LOCATION)
    val hasReceiver: Boolean get() = context.packageManager.hasSystemFeature(PackageManager.FEATURE_LOCATION_GPS) || LocationManager.GPS_PROVIDER in manager.allProviders

    val isOn: Boolean
        get() = if (Build.VERSION.SDK_INT >= 28) {
            manager.isLocationEnabled
        } else {
            @Suppress("DEPRECATION")
            Settings.Secure.getInt(context.contentResolver, Settings.Secure.LOCATION_MODE, 0) != 0
        }

    fun problem(): GpsProblem? = when {
        !hasReceiver -> GpsProblem.NO_RECEIVER
        !hasFine -> if (hasCoarse) GpsProblem.APPROXIMATE_ONLY else GpsProblem.PERMISSION
        !isOn -> GpsProblem.LOCATION_OFF
        else -> null
    }

    private fun granted(permission: String) = context.checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED
}

fun Location.toSample(altitudeM: Double?): LocationSample = LocationSample(
    latitude = latitude,
    longitude = longitude,
    timeMs = time,
    elapsedMs = elapsedRealtimeNanos / 1_000_000,
    accuracyM = if (hasAccuracy()) accuracy.toDouble() else 100.0,
    altitudeM = altitudeM,
    verticalAccuracyM = if (hasVerticalAccuracy()) verticalAccuracyMeters.toDouble() else null,
    speedMps = if (hasSpeed()) speed.toDouble() else null,
    speedAccuracyMps = if (hasSpeedAccuracy()) speedAccuracyMetersPerSecond.toDouble() else null,
    bearingDeg = if (hasBearing()) bearing.toDouble() else null,
    bearingAccuracyDeg = if (hasBearingAccuracy()) bearingAccuracyDegrees.toDouble() else null,
    isMock = if (Build.VERSION.SDK_INT >= 31) isMock else @Suppress("DEPRECATION") isFromMockProvider,
)

/**
 * Height above sea level. GPS itself measures above an ellipsoid; newer phones convert it, on older
 * ones the receiver's own correction is used. One method is kept for a whole activity, because
 * switching halfway would look like a climb.
 */
class AltitudeReference {
    private enum class Method { UNDECIDED, CONVERTED, CORRECTED, RAW }

    private var method = Method.UNDECIDED
    private var separation = 0.0
    private var firstAsked = 0L

    fun reset() {
        method = Method.UNDECIDED
        firstAsked = 0
    }

    /** [geoid] is the receiver's correction in metres, once it has sent one. */
    fun altitude(location: Location, geoid: Double?): Double? {
        val converted = if (Build.VERSION.SDK_INT >= 34 && location.hasMslAltitude()) location.mslAltitudeMeters else null
        if (method == Method.UNDECIDED) {
            val now = SystemClock.elapsedRealtime()
            if (firstAsked == 0L) firstAsked = now
            method = when {
                converted != null -> Method.CONVERTED
                geoid != null -> Method.CORRECTED.also { separation = geoid }
                now - firstAsked > PATIENCE_MS -> Method.RAW
                else -> return null
            }
        }
        return when (method) {
            Method.CONVERTED -> converted
            Method.CORRECTED -> if (location.hasAltitude()) location.altitude - separation else null
            Method.RAW -> if (location.hasAltitude()) location.altitude else null
            Method.UNDECIDED -> null
        }
    }

    private companion object {
        const val PATIENCE_MS = 15_000L
    }
}
