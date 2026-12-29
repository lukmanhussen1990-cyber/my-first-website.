package com.imranrunner.app.audio

import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.drawable.Drawable
import android.media.AudioManager
import android.media.MediaMetadata
import android.media.session.MediaController
import android.media.session.MediaSessionManager
import android.media.session.PlaybackState
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.service.notification.NotificationListenerService
import android.view.KeyEvent
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import com.imranrunner.app.model.MusicApp
import com.imranrunner.app.model.MusicState
import com.imranrunner.app.model.NowPlaying
import kotlin.math.max
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * Empty on purpose. Android only tells an app what is playing if the person has allowed it to read
 * notifications; this class is what they allow. No notification is ever looked at.
 */
class MusicAccessService : NotificationListenerService()

/** Controls whatever music app is playing. The buttons need no permission, the song title does. */
class MusicController(private val context: Context) {
    private val main = Handler(Looper.getMainLooper())
    private val audio = context.getSystemService(AudioManager::class.java)
    private val sessions = context.getSystemService(MediaSessionManager::class.java)
    private val access = ComponentName(context, MusicAccessService::class.java)
    private var watchers = 0
    private var current: MediaController? = null
    private var listening = false
    private var apps: List<MusicApp>? = null

    private val _state = MutableStateFlow(MusicState())
    val state: StateFlow<MusicState> = _state.asStateFlow()

    private val canSeeTitles: Boolean
        get() = Settings.Secure.getString(context.contentResolver, "enabled_notification_listeners").orEmpty().split(':').any { ComponentName.unflattenFromString(it) == access }

    private val refresh = object : Runnable {
        override fun run() {
            publish()
            if (watchers > 0) main.postDelayed(this, 2_000)
        }
    }

    private val callback = object : MediaController.Callback() {
        override fun onMetadataChanged(metadata: MediaMetadata?) = publish()
        override fun onPlaybackStateChanged(state: PlaybackState?) = publish()
        override fun onSessionDestroyed() = pick()
    }
    private val sessionsChanged = MediaSessionManager.OnActiveSessionsChangedListener { pick() }

    /** Keeps [state] up to date while a screen shows it. Call on the main thread. */
    fun watch(on: Boolean) {
        watchers = max(0, watchers + if (on) 1 else -1)
        if (watchers == 1 && on) {
            if (apps == null) apps = findApps()
            main.removeCallbacks(refresh)
            refresh.run()
        } else if (watchers == 0) {
            main.removeCallbacks(refresh)
            if (listening) sessions?.removeOnActiveSessionsChangedListener(sessionsChanged)
            listening = false
            follow(null)
        }
    }

    fun playPause() = current?.transportControls?.let { if (current?.playbackState.isPlaying()) it.pause() else it.play() } ?: press(KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE)
    fun next() = current?.transportControls?.skipToNext() ?: press(KeyEvent.KEYCODE_MEDIA_NEXT)
    fun previous() = current?.transportControls?.skipToPrevious() ?: press(KeyEvent.KEYCODE_MEDIA_PREVIOUS)

    fun open(app: MusicApp): Boolean {
        val intent = context.packageManager.getLaunchIntentForPackage(app.packageName) ?: return false
        context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        return true
    }

    private fun press(key: Int) {
        audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, key))
        audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, key))
        main.postDelayed(::publish, 350)
    }

    private fun PlaybackState?.isPlaying() = this?.state == PlaybackState.STATE_PLAYING || this?.state == PlaybackState.STATE_BUFFERING

    private fun pick() {
        if (watchers == 0) return
        val all = try {
            sessions?.getActiveSessions(access).orEmpty()
        } catch (_: SecurityException) {
            emptyList()
        }
        follow(all.firstOrNull { it.playbackState.isPlaying() } ?: all.firstOrNull())
        publish()
    }

    private fun follow(controller: MediaController?) {
        if (controller?.sessionToken == current?.sessionToken && current != null) return
        current?.unregisterCallback(callback)
        current = controller
        controller?.registerCallback(callback, main)
    }

    private fun publish() {
        val allowed = canSeeTitles
        if (allowed && !listening && watchers > 0) {
            try {
                sessions?.addOnActiveSessionsChangedListener(sessionsChanged, access, main)
                listening = true
                pick()
                return
            } catch (_: SecurityException) {
                // Permission was just taken away.
            }
        }
        val c = current
        val data = c?.metadata
        val title = data?.getString(MediaMetadata.METADATA_KEY_TITLE) ?: data?.getString(MediaMetadata.METADATA_KEY_DISPLAY_TITLE)
        val playing = if (c != null && !title.isNullOrBlank()) {
            NowPlaying(
                title,
                data?.getString(MediaMetadata.METADATA_KEY_ARTIST) ?: data?.getString(MediaMetadata.METADATA_KEY_ALBUM_ARTIST) ?: "",
                c.playbackState.isPlaying(),
                nameOf(c.packageName),
                (data?.getBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART) ?: data?.getBitmap(MediaMetadata.METADATA_KEY_ART) ?: data?.getBitmap(MediaMetadata.METADATA_KEY_DISPLAY_ICON))?.let(::cover),
            )
        } else {
            null
        }
        val top = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1)
        _state.value = MusicState(allowed, playing, audio.isMusicActive, audio.getStreamVolume(AudioManager.STREAM_MUSIC).toFloat() / top, apps.orEmpty())
    }

    private fun nameOf(packageName: String): String = try {
        context.packageManager.getApplicationLabel(context.packageManager.getApplicationInfo(packageName, 0)).toString()
    } catch (_: android.content.pm.PackageManager.NameNotFoundException) {
        ""
    }

    // Album covers can be thousands of pixels wide; the screen needs about a hundred.
    private var lastCover: Pair<Bitmap, ImageBitmap>? = null

    private fun cover(art: Bitmap): ImageBitmap? {
        lastCover?.let { if (it.first === art) return it.second }
        if (art.isRecycled) return null
        val scale = (160f / max(art.width, art.height)).coerceAtMost(1f)
        val small = Bitmap.createScaledBitmap(art, max(1, (art.width * scale).toInt()), max(1, (art.height * scale).toInt()), true).asImageBitmap()
        lastCover = art to small
        return small
    }

    /** Apps that offer music to others, which is how Android Auto finds them too. */
    private fun findApps(): List<MusicApp> {
        val pm = context.packageManager
        return pm.queryIntentServices(Intent("android.media.browse.MediaBrowserService"), 0)
            .map { it.serviceInfo.applicationInfo }
            .distinctBy { it.packageName }
            .filter { it.packageName != context.packageName && pm.getLaunchIntentForPackage(it.packageName) != null }
            .map { MusicApp(pm.getApplicationLabel(it).toString(), it.packageName, icon(pm.getApplicationIcon(it))) }
            .sortedBy { it.name.lowercase() }
            .take(8)
    }

    private fun icon(drawable: Drawable): ImageBitmap {
        val bitmap = Bitmap.createBitmap(96, 96, Bitmap.Config.ARGB_8888)
        drawable.setBounds(0, 0, 96, 96)
        drawable.draw(Canvas(bitmap))
        return bitmap.asImageBitmap()
    }
}
