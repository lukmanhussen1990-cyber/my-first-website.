package com.imranrunner.app.model

import androidx.compose.runtime.Immutable

enum class PermissionKind(val title: String, val reason: String, val required: Boolean = false) {
    LOCATION("Precise location", "Records your route, distance and pace. Used only while an activity or the map is open.", required = true),
    ACTIVITY("Physical activity", "Counts your steps and cadence with the phone's step sensor."),
    NOTIFICATIONS("Notifications", "Shows your live distance on the lock screen, with buttons to pause and resume."),
    BATTERY("Run without battery limits", "Some phones stop recording to save power when the screen is off. This prevents it."),
}

enum class PermissionState {
    GRANTED,

    /** Android will show its question. */
    ASK,

    /** Android no longer asks; only its settings can change it. */
    SETTINGS,

    /** This phone has nothing to allow here. */
    NOT_NEEDED,
}

@Immutable
data class PermissionItem(val kind: PermissionKind, val state: PermissionState) {
    val isFine: Boolean get() = state == PermissionState.GRANTED || state == PermissionState.NOT_NEEDED
}
