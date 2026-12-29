package com.imranrunner.app.data

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import android.net.Uri
import androidx.exifinterface.media.ExifInterface
import java.io.File
import java.io.IOException
import java.io.InputStream
import kotlin.math.max
import kotlin.math.min
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** The profile picture. It is copied into the app, cropped square and stripped of its location. */
class PhotoStore(private val context: Context) {
    private val folder = File(context.filesDir, "photos")

    fun file(name: String) = File(folder, File(name).name)

    suspend fun load(name: String?): Bitmap? = withContext(Dispatchers.IO) { name?.let { BitmapFactory.decodeFile(file(it).path) } }

    /** Returns the new file's name, or null when the picture cannot be read. */
    suspend fun save(uri: Uri): String? = withContext(Dispatchers.IO) {
        val picture = read(uri, PROFILE_SIZE) ?: return@withContext null
        val side = min(picture.width, picture.height)
        val square = Bitmap.createBitmap(picture, (picture.width - side) / 2, (picture.height - side) / 2, side, side)
        store(if (side > PROFILE_SIZE) Bitmap.createScaledBitmap(square, PROFILE_SIZE, PROFILE_SIZE, true) else square)
    }

    suspend fun saveBytes(bytes: ByteArray): String? = withContext(Dispatchers.IO) {
        val size = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size, size)
        if (size.outWidth !in 1..4_096 || size.outHeight !in 1..4_096) return@withContext null
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size)?.let(::store)
    }

    private fun store(picture: Bitmap): String? = try {
        folder.mkdirs()
        // A new name each time, so nothing shows the old picture from memory.
        val name = "profile-${System.currentTimeMillis()}.jpg"
        file(name).outputStream().use { picture.compress(Bitmap.CompressFormat.JPEG, 90, it) }
        name
    } catch (_: IOException) {
        null
    }

    suspend fun deleteExcept(name: String?) = withContext(Dispatchers.IO) { folder.listFiles()?.filter { it.name != name }?.forEach { it.delete() } }

    /** Any picture on the phone, turned upright and no larger than needed. */
    suspend fun read(uri: Uri, shortSide: Int): Bitmap? = withContext(Dispatchers.IO) {
        fun <T> open(use: (InputStream) -> T): T? = try {
            context.contentResolver.openInputStream(uri)?.use(use)
        } catch (_: IOException) {
            null
        } catch (_: SecurityException) {
            null
        }
        val size = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        open { BitmapFactory.decodeStream(it, null, size) }
        if (size.outWidth <= 0 || size.outHeight <= 0) return@withContext null
        val options = BitmapFactory.Options()
        options.inSampleSize = Integer.highestOneBit(max(1, min(size.outWidth, size.outHeight) / shortSide))
        val raw = open { BitmapFactory.decodeStream(it, null, options) } ?: return@withContext null
        val exif = open { ExifInterface(it) } ?: return@withContext raw
        val turn = Matrix()
        if (exif.isFlipped) turn.postScale(-1f, 1f)
        turn.postRotate(exif.rotationDegrees.toFloat())
        if (turn.isIdentity) raw else Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, turn, true)
    }

    private companion object {
        const val PROFILE_SIZE = 512
    }
}
