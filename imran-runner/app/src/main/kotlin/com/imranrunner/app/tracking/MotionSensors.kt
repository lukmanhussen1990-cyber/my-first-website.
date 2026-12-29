package com.imranrunner.app.tracking

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.Build
import android.os.Handler

/** The step counter and barometer inside the phone. Either may be missing. */
class MotionSensors(private val context: Context) {
    private val manager = context.getSystemService(SensorManager::class.java)
    private val stepSensor: Sensor? = manager.getDefaultSensor(Sensor.TYPE_STEP_COUNTER)
    private val pressureSensor: Sensor? = manager.getDefaultSensor(Sensor.TYPE_PRESSURE)
    private var listener: SensorEventListener? = null

    val hasSteps: Boolean get() = stepSensor != null
    val hasBarometer: Boolean get() = pressureSensor != null
    val stepsAllowed: Boolean get() = Build.VERSION.SDK_INT < 29 || context.checkSelfPermission(Manifest.permission.ACTIVITY_RECOGNITION) == PackageManager.PERMISSION_GRANTED
    val canCountSteps: Boolean get() = hasSteps && stepsAllowed

    /** [onSteps] gets the steps since its last call. Times are on the monotonic clock. */
    fun start(handler: Handler, onSteps: (count: Int, elapsedMs: Long) -> Unit, onPressure: (hectopascals: Double, elapsedMs: Long) -> Unit) {
        stop()
        val l = object : SensorEventListener {
            private var lastTotal = -1L
            private var lastPressureAt = 0L

            override fun onSensorChanged(event: SensorEvent) {
                val at = event.timestamp / 1_000_000
                when (event.sensor.type) {
                    Sensor.TYPE_STEP_COUNTER -> {
                        // The sensor counts since the phone was switched on, so only differences matter.
                        val total = event.values[0].toLong()
                        if (lastTotal in 0..total) onSteps((total - lastTotal).toInt(), at)
                        lastTotal = total
                    }
                    Sensor.TYPE_PRESSURE -> if (at - lastPressureAt >= 900) {
                        lastPressureAt = at
                        onPressure(event.values[0].toDouble(), at)
                    }
                }
            }

            override fun onAccuracyChanged(sensor: Sensor, accuracy: Int) = Unit
        }
        listener = l
        if (canCountSteps) manager.registerListener(l, stepSensor, SensorManager.SENSOR_DELAY_NORMAL, 0, handler)
        pressureSensor?.let { manager.registerListener(l, it, SensorManager.SENSOR_DELAY_NORMAL, 0, handler) }
    }

    fun stop() {
        listener?.let(manager::unregisterListener)
        listener = null
    }
}
