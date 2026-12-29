package com.imranrunner.app.model

import androidx.compose.runtime.Immutable
import androidx.compose.ui.graphics.ImageBitmap
import com.imranrunner.core.tracking.SignalQuality
import kotlinx.serialization.Serializable

/** Why positions cannot be recorded at all right now. */
enum class GpsProblem { PERMISSION, APPROXIMATE_ONLY, LOCATION_OFF, NO_RECEIVER }

@Immutable
data class GpsStatus(
    val problem: GpsProblem? = null,
    val signal: SignalQuality = SignalQuality.NONE,
    val accuracyM: Double? = null,
    val satellitesUsed: Int? = null,
    val satellitesInView: Int? = null,
    /** How long the phone has been looking for a first position. */
    val searchingMs: Long = 0,
) {
    val isReady: Boolean get() = problem == null && signal.isReady
}

/** What another app is playing, as reported by Android. */
@Immutable
data class NowPlaying(val title: String, val artist: String, val isPlaying: Boolean, val app: String, val art: ImageBitmap? = null)

@Immutable
data class MusicState(
    /** Without notification access Android does not reveal the title, but the buttons still work. */
    val canSeeTitle: Boolean = false,
    val playing: NowPlaying? = null,
    val isAudioActive: Boolean = false,
    val volume: Float = 0f,
    val apps: List<MusicApp> = emptyList(),
)

@Immutable
data class MusicApp(val name: String, val packageName: String, val icon: ImageBitmap? = null)

/** What the runner wants to see on the map. */
@Serializable
@Immutable
data class MapLayers(
    val style: MapLook = MapLook.DARK,
    val labels: Boolean = true,
    val paths: Boolean = false,
    val terrain: Boolean = false,
    val buildings: Boolean = false,
    val pastRoutes: Boolean = false,
)

@Serializable
enum class MapLook(val label: String, val description: String) {
    DARK("Dark", "The IMRAN RUNNER look"),
    CONTRAST("High contrast", "Brighter streets for sunlight"),
}
