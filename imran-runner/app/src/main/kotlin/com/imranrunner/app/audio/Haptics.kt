package com.imranrunner.app.audio

import android.content.Context
import android.os.Build
import android.os.VibrationAttributes
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.media.AudioAttributes

/** Patterns that can be told apart through a pocket or an arm band. */
class Haptics(context: Context) {
    private val vibrator: Vibrator? = if (Build.VERSION.SDK_INT >= 31) {
        context.getSystemService(VibratorManager::class.java)?.defaultVibrator
    } else {
        @Suppress("DEPRECATION")
        context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
    }

    val isSupported: Boolean get() = vibrator?.hasVibrator() == true

    fun tick() = play(0, 35)
    fun start() = play(0, 350)
    fun pause() = play(0, 90, 90, 90)
    fun resume() = play(0, 220)
    fun lap() = play(0, 60, 70, 60, 70, 60)
    fun split() = play(0, 260, 130, 260)
    fun goal() = play(0, 380, 140, 380, 140, 600)
    fun warning() = play(0, 120, 90, 120, 90, 400)

    /** Pause, vibrate, pause, vibrate … in milliseconds. */
    private fun play(vararg pattern: Long) {
        val v = vibrator?.takeIf { it.hasVibrator() } ?: return
        val effect = VibrationEffect.createWaveform(pattern, -1)
        // Declared as an alarm-like signal, because ordinary touch feedback is dropped while the screen is off.
        if (Build.VERSION.SDK_INT >= 33) {
            v.vibrate(effect, VibrationAttributes.createForUsage(VibrationAttributes.USAGE_ALARM))
        } else {
            @Suppress("DEPRECATION")
            v.vibrate(effect, AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
        }
    }
}
