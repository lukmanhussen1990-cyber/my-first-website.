package com.imranrunner.core.model

import kotlinx.serialization.Serializable

/** The three outdoor activities the app records. */
@Serializable
enum class ActivityType(
    val label: String,
    /** Title of the preparation screen. */
    val screenTitle: String,
    /** Status word on the live screen. */
    val inProgressLabel: String,
    /** Noun used in generated titles, e.g. "Morning run". */
    val noun: String,
) {
    RUN("Outdoor run", "OUTDOOR RUN", "RUNNING", "run"),
    WALK("Walk", "WALK", "WALKING", "walk"),
    CYCLE("Cycling", "CYCLING", "CYCLING", "ride"),
    ;

    /** Runs and walks have steps; pace is the natural unit for both. */
    val isOnFoot: Boolean get() = this != CYCLE
}
