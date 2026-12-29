package com.imranrunner.app.tracking

import android.annotation.SuppressLint
import android.content.Context
import android.location.Location
import android.os.Looper
import com.google.android.gms.common.ConnectionResult
import com.google.android.gms.common.GoogleApiAvailability
import com.google.android.gms.location.Granularity
import com.google.android.gms.location.LocationCallback
import com.google.android.gms.location.LocationRequest
import com.google.android.gms.location.LocationResult
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import com.imranrunner.core.tracking.AccuracyMode

/** Google's fused provider at its highest accuracy, which combines GPS with the motion sensors. */
class FusedLocationProvider(context: Context) : LocationProvider {
    private val client = LocationServices.getFusedLocationProviderClient(context)
    private var callback: LocationCallback? = null

    @SuppressLint("MissingPermission")
    override fun start(mode: AccuracyMode, looper: Looper, onLocations: (List<Location>) -> Unit, onFailed: () -> Unit) {
        stop()
        val request = LocationRequest.Builder(Priority.PRIORITY_HIGH_ACCURACY, mode.intervalMs)
            .setMinUpdateIntervalMillis(mode.intervalMs / 2)
            .setMaxUpdateDelayMillis(mode.maxBatchDelayMs)
            .setGranularity(Granularity.GRANULARITY_FINE)
            .setWaitForAccurateLocation(false)
            .build()
        val c = object : LocationCallback() {
            override fun onLocationResult(result: LocationResult) = onLocations(result.locations)
        }
        callback = c
        try {
            client.requestLocationUpdates(request, c, looper).addOnFailureListener { onFailed() }
        } catch (_: SecurityException) {
            onFailed()
        }
    }

    override fun stop() {
        callback?.let(client::removeLocationUpdates)
        callback = null
    }

    companion object {
        /** Null on phones without Google Play services. */
        fun createIfAvailable(context: Context): LocationProvider? =
            if (GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(context) == ConnectionResult.SUCCESS) FusedLocationProvider(context) else null
    }
}
