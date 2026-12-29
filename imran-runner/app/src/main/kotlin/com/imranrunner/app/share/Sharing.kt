package com.imranrunner.app.share

import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import androidx.core.content.FileProvider
import com.imranrunner.app.model.Activity
import com.imranrunner.core.export.Gpx
import com.imranrunner.core.export.RoutePrivacy
import com.imranrunner.core.model.TrackPoint
import java.io.File
import java.io.IOException
import java.io.OutputStream
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Hands pictures and routes to other apps. Nothing leaves the phone unless the person sends it. */
class Sharing(private val context: Context) {
    private val folder = File(context.cacheDir, "share")

    // region Story picture

    suspend fun storyFile(picture: Bitmap, a: Activity): File = withContext(Dispatchers.IO) {
        fresh(Gpx.fileName(a.title, a.startedAt, "png")).also { f -> f.outputStream().use { picture.compress(Bitmap.CompressFormat.PNG, 100, it) } }
    }

    val hasInstagram: Boolean get() = context.packageManager.getLaunchIntentForPackage(INSTAGRAM) != null

    /**
     * Opens Instagram's story editor with the picture. Its official story link requires a registered
     * Facebook app, so the picture goes through the same "Stories" entry that Android's share menu shows.
     */
    fun toInstagramStory(file: File): Boolean {
        val send = picture(file).setPackage(INSTAGRAM)
        val story = context.packageManager.queryIntentActivities(send, 0).firstOrNull { it.activityInfo.name.contains("story", ignoreCase = true) }
        if (story != null) send.setClassName(INSTAGRAM, story.activityInfo.name)
        return open(send)
    }

    fun share(file: File): Boolean = open(Intent.createChooser(picture(file), null))

    /** Saves to the phone's gallery. Needs no permission from Android 10 on; before that the file picker is used. */
    suspend fun saveToGallery(picture: Bitmap, a: Activity): Boolean = withContext(Dispatchers.IO) {
        if (Build.VERSION.SDK_INT < 29) return@withContext false
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, Gpx.fileName(a.title, a.startedAt, "png"))
            put(MediaStore.Images.Media.MIME_TYPE, "image/png")
            put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/IMRAN RUNNER")
            put(MediaStore.Images.Media.IS_PENDING, 1)
        }
        val resolver = context.contentResolver
        val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values) ?: return@withContext false
        try {
            resolver.openOutputStream(uri)?.use { picture.compress(Bitmap.CompressFormat.PNG, 100, it) } ?: throw IOException()
            resolver.update(uri, ContentValues().apply { put(MediaStore.Images.Media.IS_PENDING, 0) }, null, null)
            true
        } catch (_: IOException) {
            resolver.delete(uri, null, null)
            false
        }
    }

    suspend fun savePicture(picture: Bitmap, to: Uri): Boolean = write(to) { picture.compress(Bitmap.CompressFormat.PNG, 100, it) }

    private fun picture(file: File): Intent = sending(file, "image/png")

    // endregion

    // region GPX

    suspend fun shareGpx(a: Activity, points: List<TrackPoint>, hideRadiusM: Int?): Boolean {
        val file = withContext(Dispatchers.IO) { fresh(Gpx.fileName(a.title, a.startedAt)).also { f -> f.outputStream().use { gpx(it, a, points, hideRadiusM) } } }
        return open(Intent.createChooser(sending(file, GPX), null))
    }

    suspend fun saveGpx(a: Activity, points: List<TrackPoint>, hideRadiusM: Int?, to: Uri): Boolean = write(to) { gpx(it, a, points, hideRadiusM) }

    private fun gpx(out: OutputStream, a: Activity, points: List<TrackPoint>, hideRadiusM: Int?) {
        val shown = if (hideRadiusM != null) RoutePrivacy.trim(points, hideRadiusM.toDouble()) else points
        val writer = out.bufferedWriter()
        Gpx.write(writer, a.title, a.type, a.startedAtMs, shown, a.notes)
        writer.flush()
    }

    // endregion

    private suspend fun write(to: Uri, block: (OutputStream) -> Unit): Boolean = withContext(Dispatchers.IO) {
        try {
            context.contentResolver.openOutputStream(to, "wt")?.use(block) != null
        } catch (_: IOException) {
            false
        }
    }

    private fun sending(file: File, type: String): Intent {
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.files", file)
        return Intent(Intent.ACTION_SEND).setType(type).putExtra(Intent.EXTRA_STREAM, uri).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            .apply { clipData = ClipData.newRawUri(null, uri) }
    }

    private fun open(intent: Intent): Boolean = try {
        context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        true
    } catch (_: ActivityNotFoundException) {
        false
    }

    /** Older shared files are removed first; by now whoever received them has made a copy. */
    private fun fresh(name: String): File {
        folder.mkdirs()
        folder.listFiles()?.filter { System.currentTimeMillis() - it.lastModified() > 3_600_000 }?.forEach { it.delete() }
        return File(folder, name)
    }

    companion object {
        const val INSTAGRAM = "com.instagram.android"
        const val GPX = "application/gpx+xml"
    }
}
