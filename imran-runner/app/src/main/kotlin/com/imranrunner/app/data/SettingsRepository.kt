package com.imranrunner.app.data

import android.content.Context
import androidx.datastore.core.CorruptionException
import androidx.datastore.core.DataStore
import androidx.datastore.core.DataStoreFactory
import androidx.datastore.core.Serializer
import androidx.datastore.core.handlers.ReplaceFileCorruptionHandler
import androidx.datastore.dataStoreFile
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.Profile
import java.io.InputStream
import java.io.OutputStream
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.stateIn
import kotlinx.serialization.KSerializer
import kotlinx.serialization.json.Json

/** Who is running and how they like the app. Null until it has been read from storage. */
data class UserData(val profile: Profile, val settings: AppSettings)

class SettingsRepository(context: Context, private val scope: CoroutineScope) {
    private val profileStore = store(context, "profile.json", Profile.serializer(), Profile())
    private val settingsStore = store(context, "settings.json", AppSettings.serializer(), AppSettings())

    val profile: Flow<Profile> = profileStore.data
    val settings: Flow<AppSettings> = settingsStore.data
    val user: StateFlow<UserData?> = combine(profile, settings, ::UserData).stateIn(scope, SharingStarted.Eagerly, null)

    suspend fun current(): UserData = UserData(profile.first(), settings.first())
    suspend fun updateProfile(change: (Profile) -> Profile) { profileStore.updateData { change(it) } }
    suspend fun updateSettings(change: (AppSettings) -> AppSettings) { settingsStore.updateData { change(it) } }

    suspend fun reset() {
        profileStore.updateData { Profile() }
        settingsStore.updateData { AppSettings() }
    }

    private fun <T> store(context: Context, file: String, serializer: KSerializer<T>, default: T): DataStore<T> = DataStoreFactory.create(
        serializer = JsonSerializer(serializer, default),
        corruptionHandler = ReplaceFileCorruptionHandler { default },
        scope = scope,
        produceFile = { context.dataStoreFile(file) },
    )

    private class JsonSerializer<T>(private val serializer: KSerializer<T>, override val defaultValue: T) : Serializer<T> {
        override suspend fun readFrom(input: InputStream): T = try {
            json.decodeFromString(serializer, input.readBytes().decodeToString())
        } catch (e: IllegalArgumentException) {
            throw CorruptionException("Unreadable settings", e)
        }

        override suspend fun writeTo(t: T, output: OutputStream) = output.write(json.encodeToString(serializer, t).encodeToByteArray())
    }

    companion object {
        /** Settings added by a later version, or removed since, never make older files unreadable. */
        val json = Json { ignoreUnknownKeys = true; encodeDefaults = true; coerceInputValues = true }
    }
}
