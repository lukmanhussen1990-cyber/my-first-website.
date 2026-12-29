package com.imranrunner.core.model

import kotlinx.serialization.Serializable

@Serializable
enum class UnitSystem(
    /** Metres in one distance unit: a kilometre or an international mile. */
    val metersPerUnit: Double,
    val distanceLabel: String,
    val spokenSingular: String,
    val spokenPlural: String,
) {
    METRIC(1_000.0, "km", "kilometre", "kilometres"),
    IMPERIAL(1_609.344, "mi", "mile", "miles"),
    ;

    val paceLabel: String get() = "/$distanceLabel"
    val speedLabel: String get() = if (this == METRIC) "km/h" else "mph"
    val elevationLabel: String get() = if (this == METRIC) "m" else "ft"

    fun toUnits(meters: Double): Double = meters / metersPerUnit
    fun toMeters(units: Double): Double = units * metersPerUnit
    fun elevation(meters: Double): Double = if (this == METRIC) meters else meters / METERS_PER_FOOT

    companion object {
        const val METERS_PER_FOOT = 0.3048
        const val KG_PER_POUND = 0.45359237
        const val CM_PER_INCH = 2.54
    }
}
