package com.imranrunner.app.map

import android.content.Context
import org.maplibre.android.MapLibre
import org.maplibre.android.offline.OfflineManager

/** Starts the map library the first time a map is needed, which keeps the app's own start fast. */
object MapEngine {
    private var started = false

    /** Main thread only. */
    fun start(context: Context) {
        if (started) return
        started = true
        MapLibre.getInstance(context.applicationContext)
        // Areas seen once stay visible without a connection. 200 MB is roughly a large city in full detail.
        OfflineManager.getInstance(context.applicationContext).setMaximumAmbientCacheSize(200L * 1024 * 1024, ignored)
    }

    fun clearStoredMaps(context: Context) {
        start(context)
        OfflineManager.getInstance(context.applicationContext).clearAmbientCache(ignored)
    }

    private val ignored = object : OfflineManager.FileSourceCallback {
        override fun onSuccess() = Unit
        override fun onError(message: String) = Unit
    }
}
