package com.imranrunner.app.tracking

import android.annotation.SuppressLint
import android.content.Context
import android.location.GnssStatus
import android.location.LocationManager
import android.location.OnNmeaMessageListener
import android.os.Handler
import com.imranrunner.core.sensor.NmeaGeoid

/** Counts satellites and reads the sea-level correction from the receiver's own messages. */
class GnssMonitor(context: Context) {
    private val manager = context.getSystemService(LocationManager::class.java)
    private var running = false

    var satellitesUsed: Int? = null
        private set
    var satellitesInView: Int? = null
        private set
    var geoidM: Double? = null
        private set

    private val status = object : GnssStatus.Callback() {
        override fun onSatelliteStatusChanged(status: GnssStatus) {
            satellitesInView = status.satelliteCount
            satellitesUsed = (0 until status.satelliteCount).count(status::usedInFix)
        }

        override fun onStopped() {
            satellitesUsed = null
            satellitesInView = null
        }
    }
    private val nmea = OnNmeaMessageListener { message, _ -> NmeaGeoid.separation(message)?.let { geoidM = it } }

    @SuppressLint("MissingPermission")
    fun start(handler: Handler) {
        if (running) return
        try {
            running = manager.registerGnssStatusCallback(status, handler)
            manager.addNmeaListener(nmea, handler)
        } catch (_: SecurityException) {
            running = false
        }
    }

    fun stop() {
        if (!running) return
        running = false
        manager.unregisterGnssStatusCallback(status)
        manager.removeNmeaListener(nmea)
        satellitesUsed = null
        satellitesInView = null
    }
}
