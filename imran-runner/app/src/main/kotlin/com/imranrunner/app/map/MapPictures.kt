package com.imranrunner.app.map

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.os.Handler
import android.os.SystemClock
import android.util.LruCache
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import com.imranrunner.app.model.Activity
import com.imranrunner.app.model.MapLayers
import com.imranrunner.app.ui.components.ThumbnailFrame
import com.imranrunner.core.geo.RouteCamera
import java.io.File
import java.io.IOException
import java.util.Locale
import kotlin.coroutines.resume
import kotlin.math.roundToInt
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import org.maplibre.android.camera.CameraPosition
import org.maplibre.android.geometry.LatLng
import org.maplibre.android.maps.Style
import org.maplibre.android.snapshotter.MapSnapshotter

/**
 * Still pictures of the map for lists, summaries and stories. Each is rendered once and kept, so
 * the history scrolls smoothly and shows its maps without a connection too.
 */
class MapPictures(private val context: Context) {
    private val folder = File(context.cacheDir, "maps")
    private val memory = object : LruCache<String, ImageBitmap>(24 * 1024 * 1024) {
        override fun sizeOf(key: String, value: ImageBitmap) = value.width * value.height * 4
    }
    private val oneAtATime = Mutex()
    private val failedAt = HashMap<String, Long>()

    /** The map behind a small route picture, or null while offline somewhere new. */
    suspend fun thumbnail(a: Activity): ImageBitmap? = a.route.bounds?.let { picture(ThumbnailFrame.camera(it), MapLayers(labels = false)) }

    /** Already in memory, so that it is there in the very first frame. */
    fun ready(a: Activity): ImageBitmap? = a.route.bounds?.let { memory.get(key(ThumbnailFrame.camera(it), MapLayers(labels = false), RATIO)) }

    /** [camera] is measured in dp; the picture has [ratio] pixels for each. */
    suspend fun picture(camera: RouteCamera, layers: MapLayers, ratio: Float = RATIO): ImageBitmap? {
        val key = key(camera, layers, ratio)
        memory.get(key)?.let { return it }
        val file = File(folder, "$key.jpg")
        withContext(Dispatchers.IO) { if (file.exists()) BitmapFactory.decodeFile(file.path) else null }?.let { return it.asImageBitmap().also { b -> memory.put(key, b) } }
        return oneAtATime.withLock {
            memory.get(key)?.let { return@withLock it }
            // No connection: asking again for every row that scrolls by would only cost battery.
            failedAt[key]?.let { if (SystemClock.elapsedRealtime() - it < RETRY_MS) return@withLock null }
            val bitmap = withTimeoutOrNull(TIMEOUT_MS) { render(camera, layers, ratio) }
            if (bitmap == null) {
                failedAt[key] = SystemClock.elapsedRealtime()
                return@withLock null
            }
            store(file, bitmap)
            bitmap.asImageBitmap().also { memory.put(key, it) }
        }
    }

    private suspend fun render(camera: RouteCamera, layers: MapLayers, ratio: Float): Bitmap? = withContext(Dispatchers.Main) {
        MapEngine.start(context)
        suspendCancellableCoroutine { waiting ->
            val options = MapSnapshotter.Options(camera.width.roundToInt(), camera.height.roundToInt())
                .withPixelRatio(ratio)
                .withStyleBuilder(Style.Builder().fromJson(MapStyle.json(layers)))
                .withCameraPosition(CameraPosition.Builder().target(LatLng(camera.center.latitude, camera.center.longitude)).zoom(camera.zoom).build())
                .withLogo(false)
                // The app writes the credit itself, in a size that fits the picture.
                .withAttribution(false)
            val snapshotter = MapSnapshotter(context, options)
            waiting.invokeOnCancellation { Handler(context.mainLooper).post { snapshotter.cancel() } }
            snapshotter.start(
                { shot -> if (waiting.isActive) waiting.resume(shot.bitmap) },
                { if (waiting.isActive) waiting.resume(null) },
            )
        }
    }

    private suspend fun store(file: File, bitmap: Bitmap) = withContext(Dispatchers.IO) {
        try {
            folder.mkdirs()
            val part = File(folder, "${file.name}.part")
            part.outputStream().use { bitmap.compress(Bitmap.CompressFormat.JPEG, 92, it) }
            part.renameTo(file)
            trim()
        } catch (_: IOException) {
            // A full phone only means the picture is drawn again next time.
        }
        Unit
    }

    private fun trim() {
        val files = folder.listFiles().orEmpty()
        var size = files.sumOf { it.length() }
        for (f in files.sortedBy { it.lastModified() }) {
            if (size <= DISK_LIMIT) break
            size -= f.length()
            f.delete()
        }
    }

    suspend fun clear() = withContext(Dispatchers.IO) {
        memory.evictAll()
        folder.deleteRecursively()
        Unit
    }

    private fun key(c: RouteCamera, l: MapLayers, ratio: Float): String = String.format(
        Locale.US, "v%d_%.5f_%.5f_%.3f_%dx%d_%.2f_%s%s%s%s%s", STYLE_VERSION, c.center.latitude, c.center.longitude, c.zoom, c.width.roundToInt(), c.height.roundToInt(), ratio,
        l.style.name.first(), if (l.labels) "l" else "", if (l.paths) "p" else "", if (l.terrain) "t" else "", if (l.buildings) "b" else "",
    )

    private companion object {
        const val RATIO = 2f
        /** Raise when the look of the map changes, so old pictures are not reused. */
        const val STYLE_VERSION = 1
        const val TIMEOUT_MS = 25_000L
        const val RETRY_MS = 60_000L
        const val DISK_LIMIT = 80L * 1024 * 1024
    }
}
