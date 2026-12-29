package com.imranrunner.app.data

import android.content.Context
import android.net.Uri
import com.imranrunner.app.BuildConfig
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.Profile
import com.imranrunner.core.export.ActivitiesCsv
import com.imranrunner.core.export.BackupActivity
import com.imranrunner.core.export.BackupJson
import com.imranrunner.core.export.BackupManifest
import com.imranrunner.core.export.Gpx
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.time.format.DateTimeFormatter
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Something the person should read, in their words. */
class BackupException(message: String) : IOException(message)

data class RestoreResult(val added: Int, val alreadyThere: Int, val damaged: Int)

/** Writes and reads the backup file, and the readable export of all personal data. */
class BackupManager(private val context: Context, private val activities: ActivityRepository, private val settings: SettingsRepository, private val photos: PhotoStore) {
    suspend fun backup(to: Uri): Int = withContext(Dispatchers.IO) {
        val user = settings.current()
        val count = output(to) { write(it, user) }
        settings.updateSettings { it.copy(lastBackupMs = System.currentTimeMillis()) }
        count
    }

    private suspend fun write(out: OutputStream, user: UserData): Int {
        val ids = activities.current().map { it.id }
        val zip = ZipOutputStream(out.buffered())
        zip.putNextEntry(ZipEntry(BackupManifest.MANIFEST_ENTRY))
        val manifest = BackupManifest(
            createdAtMs = System.currentTimeMillis(),
            appVersion = BuildConfig.VERSION_NAME,
            activityCount = ids.size,
            profile = SettingsRepository.json.encodeToString(Profile.serializer(), user.profile),
            settings = SettingsRepository.json.encodeToString(AppSettings.serializer(), user.settings),
        )
        zip.write(BackupJson.json.encodeToString(BackupManifest.serializer(), manifest).encodeToByteArray())
        zip.closeEntry()
        user.profile.photo?.let(photos::file)?.takeIf { it.exists() }?.let { photo ->
            zip.putNextEntry(ZipEntry(BackupManifest.PHOTO_ENTRY))
            photo.inputStream().use { it.copyTo(zip) }
            zip.closeEntry()
        }
        var count = 0
        for (id in ids) {
            val a = activities.export(id) ?: continue
            zip.putNextEntry(ZipEntry("${BackupManifest.ACTIVITY_PREFIX}${a.uuid}.json"))
            zip.write(BackupJson.json.encodeToString(BackupActivity.serializer(), a).encodeToByteArray())
            zip.closeEntry()
            count++
        }
        zip.finish()
        return count
    }

    /**
     * Adds what is in the file. Names inside the archive are only compared, never used as paths, and every
     * entry has a size limit, so a prepared file can neither write elsewhere nor fill the phone.
     */
    suspend fun restore(from: Uri): RestoreResult = withContext(Dispatchers.IO) {
        val input = try {
            context.contentResolver.openInputStream(from)
        } catch (_: IOException) {
            null
        } ?: throw BackupException("The file could not be opened.")
        val existing = activities.uuids().toMutableSet()
        var manifest: BackupManifest? = null
        var photo: String? = null
        var added = 0
        var known = 0
        var damaged = 0
        input.use { raw ->
            val zip = ZipInputStream(raw.buffered())
            while (true) {
                val entry = zip.nextEntry ?: break
                val name = entry.name
                if (manifest == null) {
                    if (name != BackupManifest.MANIFEST_ENTRY) throw BackupException(NOT_A_BACKUP)
                    manifest = try {
                        BackupJson.json.decodeFromString(BackupManifest.serializer(), read(zip, MANIFEST_LIMIT).decodeToString())
                    } catch (_: IllegalArgumentException) {
                        throw BackupException(NOT_A_BACKUP)
                    }
                    manifest?.problem()?.let { throw BackupException(it) }
                } else if (name == BackupManifest.PHOTO_ENTRY) {
                    photo = photos.saveBytes(read(zip, PHOTO_LIMIT))
                } else if (name.startsWith(BackupManifest.ACTIVITY_PREFIX)) {
                    try {
                        val activity = BackupJson.json.decodeFromString(BackupActivity.serializer(), read(zip, ACTIVITY_LIMIT).decodeToString())
                        if (activity.uuid in existing) {
                            known++
                        } else {
                            activities.import(activity)
                            existing += activity.uuid
                            added++
                        }
                    } catch (_: IllegalArgumentException) {
                        damaged++
                    }
                }
            }
        }
        val m = manifest ?: throw BackupException(NOT_A_BACKUP)
        restoreUser(m, photo)
        RestoreResult(added, known, damaged)
    }

    private suspend fun restoreUser(m: BackupManifest, photo: String?) {
        val json = SettingsRepository.json
        try {
            m.settings?.let { text ->
                val s = json.decodeFromString(AppSettings.serializer(), text)
                settings.updateSettings { s.copy(onboarded = true, lastBackupMs = maxOf(it.lastBackupMs, m.createdAtMs), heartSensor = it.heartSensor ?: s.heartSensor) }
            }
            m.profile?.let { text ->
                val p = json.decodeFromString(Profile.serializer(), text)
                settings.updateProfile { p.copy(photo = photo) }
                photos.deleteExcept(photo)
            }
        } catch (_: IllegalArgumentException) {
            // The activities matter most; unreadable preferences simply stay as they were.
        }
    }

    /** Everything about the person in formats other programs can open: a table, GPX routes and the profile. */
    suspend fun export(to: Uri): Int = withContext(Dispatchers.IO) {
        val user = settings.current()
        output(to) { out ->
            val list = activities.current()
            val zip = ZipOutputStream(out.buffered())
            zip.putNextEntry(ZipEntry("activities.csv"))
            val table = zip.writer()
            // Excel only recognises UTF-8 with this mark at the start.
            table.append('\uFEFF').append(ActivitiesCsv.HEADER).append("\r\n")
            for (a in list) {
                val started = DateTimeFormatter.ISO_LOCAL_DATE_TIME.format(a.startedAt)
                table.append(ActivitiesCsv.row(started, a.type, a.title, a.distanceM, a.movingMs, a.elapsedMs, a.calories, a.elevationGainM, a.maxSpeedMps, a.averageHeartRate, a.steps, a.notes)).append("\r\n")
            }
            table.flush()
            zip.closeEntry()
            val used = HashSet<String>()
            for (a in list) {
                val points = activities.points(a.id)
                if (points.isEmpty()) continue
                var name = Gpx.fileName(a.title, a.startedAt)
                if (!used.add(name)) name = "${name.removeSuffix(".gpx")}_${a.id}.gpx".also(used::add)
                zip.putNextEntry(ZipEntry("routes/$name"))
                val writer = zip.writer()
                Gpx.write(writer, a.title, a.type, a.startedAtMs, points, a.notes)
                writer.flush()
                zip.closeEntry()
            }
            zip.putNextEntry(ZipEntry("profile.json"))
            zip.write(SettingsRepository.json.encodeToString(Profile.serializer(), user.profile.copy(photo = null)).encodeToByteArray())
            zip.closeEntry()
            user.profile.photo?.let(photos::file)?.takeIf { it.exists() }?.let { photo ->
                zip.putNextEntry(ZipEntry("profile-picture.jpg"))
                photo.inputStream().use { it.copyTo(zip) }
                zip.closeEntry()
            }
            zip.finish()
            list.size
        }
    }

    private suspend fun <T> output(to: Uri, block: suspend (OutputStream) -> T): T {
        val out = try {
            // "wt" also shortens a longer file that is being replaced.
            context.contentResolver.openOutputStream(to, "wt")
        } catch (_: IOException) {
            null
        } ?: throw BackupException("The file could not be written.")
        return out.use { block(it) }
    }

    private fun read(input: InputStream, limit: Int): ByteArray {
        val out = ByteArrayOutputStream()
        val buffer = ByteArray(16_384)
        while (true) {
            val n = input.read(buffer)
            if (n < 0) return out.toByteArray()
            out.write(buffer, 0, n)
            if (out.size() > limit) throw BackupException("This file contains far more data than an IMRAN RUNNER backup can.")
        }
    }

    private companion object {
        const val NOT_A_BACKUP = "This file is not an IMRAN RUNNER backup."
        const val MANIFEST_LIMIT = 256 * 1024
        const val PHOTO_LIMIT = 8 * 1024 * 1024
        /** A day of recording once a second is about 12 MB. */
        const val ACTIVITY_LIMIT = 48 * 1024 * 1024
    }
}
