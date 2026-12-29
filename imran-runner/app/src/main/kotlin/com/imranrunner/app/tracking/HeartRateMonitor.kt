package com.imranrunner.app.tracking

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCallback
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothProfile
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanFilter
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.ParcelUuid
import android.os.SystemClock
import androidx.core.content.ContextCompat
import com.imranrunner.app.model.HeartSensor
import com.imranrunner.core.sensor.HeartRateMeasurement
import java.util.UUID
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

data class HeartState(
    val scanning: Boolean = false,
    val found: List<HeartSensor> = emptyList(),
    val sensor: HeartSensor? = null,
    val connected: Boolean = false,
    /** Null as soon as the strap has been silent for a few seconds. */
    val bpm: Int? = null,
    val batteryPercent: Int? = null,
)

/** Chest straps, arm bands and watches that use Bluetooth's standard heart-rate service. */
@SuppressLint("MissingPermission")
class HeartRateMonitor(private val context: Context) {
    private val adapter = context.getSystemService(BluetoothManager::class.java)?.adapter
    private val main = Handler(Looper.getMainLooper())
    private var gatt: BluetoothGatt? = null
    private var listener: ((bpm: Int, elapsedMs: Long) -> Unit)? = null

    private val _state = MutableStateFlow(HeartState())
    val state: StateFlow<HeartState> = _state.asStateFlow()

    val isSupported: Boolean get() = adapter != null && context.packageManager.hasSystemFeature(PackageManager.FEATURE_BLUETOOTH_LE)
    val isOn: Boolean get() = adapter?.isEnabled == true

    /** Before Android 12, finding Bluetooth devices needed the location permission instead. */
    val permissions: List<String> = if (Build.VERSION.SDK_INT >= 31) listOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT) else listOf(Manifest.permission.ACCESS_FINE_LOCATION)
    val isAllowed: Boolean get() = permissions.all { context.checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }

    /** Every heartbeat reading, on the main thread. */
    fun setListener(l: ((bpm: Int, elapsedMs: Long) -> Unit)?) { listener = l }

    // region Finding

    private val scanCallback = object : ScanCallback() {
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            val name = result.scanRecord?.deviceName ?: result.device.name ?: "Heart rate sensor"
            val sensor = HeartSensor(result.device.address, name)
            _state.update { s -> if (s.found.any { it.address == sensor.address }) s else s.copy(found = s.found + sensor) }
        }

        override fun onScanFailed(errorCode: Int) = _state.update { it.copy(scanning = false) }
    }
    private val endScan = Runnable { stopScan() }

    fun startScan() {
        val scanner = adapter?.bluetoothLeScanner
        if (!isAllowed || !isOn || scanner == null || _state.value.scanning) return
        _state.update { it.copy(scanning = true, found = emptyList()) }
        val filter = ScanFilter.Builder().setServiceUuid(ParcelUuid(HEART_RATE_SERVICE)).build()
        val settings = ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build()
        scanner.startScan(listOf(filter), settings, scanCallback)
        main.postDelayed(endScan, SCAN_MS)
    }

    fun stopScan() {
        main.removeCallbacks(endScan)
        if (!_state.value.scanning) return
        _state.update { it.copy(scanning = false) }
        if (isAllowed && isOn) adapter?.bluetoothLeScanner?.stopScan(scanCallback)
    }

    // endregion

    // region Listening

    /** Connects and keeps reconnecting by itself until [disconnect]. */
    fun connect(sensor: HeartSensor) {
        main.post {
            if (gatt != null && _state.value.sensor == sensor) return@post
            close()
            _state.update { it.copy(sensor = sensor) }
            if (!watchingBluetooth) {
                watchingBluetooth = true
                ContextCompat.registerReceiver(context, bluetoothSwitched, IntentFilter(BluetoothAdapter.ACTION_STATE_CHANGED), ContextCompat.RECEIVER_NOT_EXPORTED)
            }
            open(sensor)
        }
    }

    fun disconnect() {
        main.post {
            close()
            if (watchingBluetooth) {
                watchingBluetooth = false
                context.unregisterReceiver(bluetoothSwitched)
            }
            _state.update { it.copy(sensor = null) }
        }
    }

    private var watchingBluetooth = false
    private val bluetoothSwitched = object : BroadcastReceiver() {
        override fun onReceive(c: Context, intent: Intent) {
            val sensor = _state.value.sensor ?: return
            when (intent.getIntExtra(BluetoothAdapter.EXTRA_STATE, 0)) {
                BluetoothAdapter.STATE_ON -> open(sensor)
                BluetoothAdapter.STATE_OFF, BluetoothAdapter.STATE_TURNING_OFF -> close()
            }
        }
    }

    private fun open(sensor: HeartSensor) {
        if (gatt != null || !isAllowed || !isOn) return
        val device: BluetoothDevice = try {
            adapter?.getRemoteDevice(sensor.address) ?: return
        } catch (_: IllegalArgumentException) {
            return
        }
        // Waits in the background until the strap is worn; it costs next to no power.
        gatt = device.connectGatt(context, true, callback, BluetoothDevice.TRANSPORT_LE)
    }

    private fun close() {
        main.removeCallbacks(silence)
        gatt?.let { g ->
            if (isAllowed) {
                g.disconnect()
                g.close()
            }
        }
        gatt = null
        _state.update { it.copy(connected = false, bpm = null, batteryPercent = null) }
    }

    private val silence = Runnable { _state.update { it.copy(bpm = null) } }

    private val callback = object : BluetoothGattCallback() {
        override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
            main.post {
                if (g !== gatt) return@post
                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    _state.update { it.copy(connected = true) }
                    g.discoverServices()
                } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                    _state.update { it.copy(connected = false, bpm = null) }
                }
            }
        }

        override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
            val measurement = g.getService(HEART_RATE_SERVICE)?.getCharacteristic(HEART_RATE_MEASUREMENT) ?: return
            g.setCharacteristicNotification(measurement, true)
            val switch = measurement.getDescriptor(CLIENT_CONFIG) ?: return
            if (Build.VERSION.SDK_INT >= 33) {
                g.writeDescriptor(switch, BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE)
            } else {
                @Suppress("DEPRECATION")
                switch.value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
                @Suppress("DEPRECATION")
                g.writeDescriptor(switch)
            }
        }

        // Bluetooth handles one request at a time, so the battery is read once notifications are on.
        override fun onDescriptorWrite(g: BluetoothGatt, descriptor: BluetoothGattDescriptor, status: Int) {
            g.getService(BATTERY_SERVICE)?.getCharacteristic(BATTERY_LEVEL)?.let(g::readCharacteristic)
        }

        @Deprecated("Called by Android 12 and older")
        @Suppress("DEPRECATION")
        override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic) {
            if (Build.VERSION.SDK_INT < 33) c.value?.let { onMeasurement(g, c.uuid, it) }
        }

        override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray) = onMeasurement(g, c.uuid, value)

        @Deprecated("Called by Android 12 and older")
        @Suppress("DEPRECATION")
        override fun onCharacteristicRead(g: BluetoothGatt, c: BluetoothGattCharacteristic, status: Int) {
            if (Build.VERSION.SDK_INT < 33) c.value?.let { onBattery(c.uuid, it) }
        }

        override fun onCharacteristicRead(g: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray, status: Int) = onBattery(c.uuid, value)
    }

    private fun onMeasurement(g: BluetoothGatt, uuid: UUID, value: ByteArray) {
        if (uuid != HEART_RATE_MEASUREMENT) return
        val reading = HeartRateMeasurement.parse(value) ?: return
        val at = SystemClock.elapsedRealtime()
        main.post {
            if (g !== gatt || reading.bpm !in 25..250 || reading.hasContact == false) return@post
            _state.update { it.copy(connected = true, bpm = reading.bpm) }
            main.removeCallbacks(silence)
            main.postDelayed(silence, SILENT_AFTER_MS)
            listener?.invoke(reading.bpm, at)
        }
    }

    private fun onBattery(uuid: UUID, value: ByteArray) {
        if (uuid == BATTERY_LEVEL && value.isNotEmpty()) _state.update { it.copy(batteryPercent = value[0].toInt().coerceIn(0, 100)) }
    }

    // endregion

    private companion object {
        val HEART_RATE_SERVICE: UUID = UUID.fromString("0000180d-0000-1000-8000-00805f9b34fb")
        val HEART_RATE_MEASUREMENT: UUID = UUID.fromString("00002a37-0000-1000-8000-00805f9b34fb")
        val BATTERY_SERVICE: UUID = UUID.fromString("0000180f-0000-1000-8000-00805f9b34fb")
        val BATTERY_LEVEL: UUID = UUID.fromString("00002a19-0000-1000-8000-00805f9b34fb")
        val CLIENT_CONFIG: UUID = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
        const val SCAN_MS = 30_000L
        const val SILENT_AFTER_MS = 6_000L
    }
}
