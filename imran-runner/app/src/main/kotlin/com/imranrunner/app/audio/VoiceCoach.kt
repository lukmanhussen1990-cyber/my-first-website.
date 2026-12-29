package com.imranrunner.app.audio

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Speaks through Android's own text-to-speech engine and lowers the music while it does. */
class VoiceCoach(private val context: Context) {
    private val main = Handler(Looper.getMainLooper())
    private val audio = context.getSystemService(AudioManager::class.java)
    private val attributes = AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()
    private val focus = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK).setAudioAttributes(attributes).setOnAudioFocusChangeListener {}.build()

    private var engine: TextToSpeech? = null
    private var ready = false
    private val waiting = ArrayDeque<Pair<String, Float>>()
    private var speaking = 0
    private var counter = 0

    private val _problem = MutableStateFlow<String?>(null)
    /** Why nothing can be heard, in words for the settings page. */
    val problem: StateFlow<String?> = _problem.asStateFlow()

    /** Starts the engine ahead of time, so the first sentence is not late. */
    fun prepare() = onMain { start() }

    /** [rate] is 1 for normal speed. */
    fun say(text: String, rate: Float = 1f) {
        if (text.isBlank()) return
        onMain {
            start()
            if (ready) speak(text, rate) else if (waiting.size < 3) waiting += text to rate
        }
    }

    fun stop() = onMain {
        waiting.clear()
        engine?.stop()
        speaking = 0
        audio.abandonAudioFocusRequest(focus)
    }

    /** Frees the engine once no activity needs it. */
    fun release() = onMain {
        waiting.clear()
        engine?.shutdown()
        engine = null
        ready = false
        speaking = 0
        audio.abandonAudioFocusRequest(focus)
    }

    private fun start() {
        if (engine != null) return
        var created: TextToSpeech? = null
        created = TextToSpeech(context) { status -> main.post { if (engine === created) onStarted(status) } }
        engine = created
    }

    private fun onStarted(status: Int) {
        val tts = engine ?: return
        if (status != TextToSpeech.SUCCESS) {
            _problem.value = "This phone has no speech engine. Install \"Speech Services by Google\" to hear the coach."
            waiting.clear()
            tts.shutdown()
            engine = null
            return
        }
        // The coach speaks English, so an English voice is needed whatever language the phone uses.
        val wanted = if (Locale.getDefault().language == "en") listOf(Locale.getDefault(), Locale.UK, Locale.US) else listOf(Locale.UK, Locale.US)
        val found = wanted.firstOrNull { tts.isLanguageAvailable(it) >= TextToSpeech.LANG_AVAILABLE }
        if (found == null) {
            _problem.value = "The speech engine has no English voice yet. Add one under \"Voice and language\"."
            waiting.clear()
            return
        }
        tts.language = found
        tts.setAudioAttributes(attributes)
        tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(id: String?) = Unit
            override fun onDone(id: String?) = finished()
            @Deprecated("Called by older engines")
            override fun onError(id: String?) = finished()
            override fun onError(id: String?, code: Int) = finished()
            override fun onStop(id: String?, interrupted: Boolean) = finished()
        })
        _problem.value = null
        ready = true
        while (waiting.isNotEmpty()) waiting.removeFirst().let { (text, rate) -> speak(text, rate) }
    }

    private fun speak(text: String, rate: Float) {
        val tts = engine ?: return
        if (speaking == 0) audio.requestAudioFocus(focus)
        tts.setSpeechRate(rate)
        if (tts.speak(text, TextToSpeech.QUEUE_ADD, Bundle(), "coach-${counter++}") == TextToSpeech.SUCCESS) {
            speaking++
        } else {
            if (speaking == 0) audio.abandonAudioFocusRequest(focus)
            // The engine died, as they do after an update. The next sentence starts a new one.
            engine = null
            ready = false
        }
    }

    private fun finished() = onMain {
        speaking = (speaking - 1).coerceAtLeast(0)
        if (speaking == 0) audio.abandonAudioFocusRequest(focus)
    }

    private fun onMain(block: () -> Unit) {
        if (Looper.myLooper() == Looper.getMainLooper()) block() else main.post(block)
    }
}
