package com.imranrunner.core.format

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.UnitSystem
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.YearMonth
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.floor
import kotlin.math.roundToInt
import kotlin.math.roundToLong

/** Turns measurements into the text on screen. Digits stay Latin because the display fonts are. */
object Formats {
    const val NO_PACE = "--:--"
    private val locale = Locale.ENGLISH
    private val dayFormat = DateTimeFormatter.ofPattern("EEE, MMM d", locale)
    private val dayYearFormat = DateTimeFormatter.ofPattern("EEE, MMM d, yyyy", locale)
    private val timeFormat = DateTimeFormatter.ofPattern("h:mm a", locale)
    private val monthFormat = DateTimeFormatter.ofPattern("MMMM yyyy", locale)
    private val shortMonthFormat = DateTimeFormatter.ofPattern("MMM yyyy", locale)

    /** Rounded down: 4.996 km reads 4.99, so 5.00 only appears once it has really been run. */
    fun distance(meters: Double, unit: UnitSystem, decimals: Int = 2): String {
        var scale = 1.0
        repeat(decimals) { scale *= 10 }
        val value = floor(unit.toUnits(meters.coerceAtLeast(0.0)) * scale + 1e-6) / scale
        return String.format(Locale.US, "%.${decimals}f", value)
    }

    /** Two decimals normally, one from 1000 up, so lifetime totals still fit. */
    fun totalDistance(meters: Double, unit: UnitSystem): String = distance(meters, unit, if (unit.toUnits(meters) >= 1_000) 1 else 2)

    /** "100", "21.1": a goal the runner typed. */
    fun goalDistance(meters: Double, unit: UnitSystem): String {
        val v = (unit.toUnits(meters) * 100).roundToLong() / 100.0
        return if (v == floor(v)) v.toLong().toString() else String.format(Locale.US, "%.2f", v).trimEnd('0').trimEnd('.')
    }

    /** "25:00", or "1:05:12" from an hour up. */
    fun duration(ms: Long): String {
        val total = (ms / 1_000).coerceAtLeast(0)
        val h = total / 3_600
        val m = total % 3_600 / 60
        val s = total % 60
        return if (h > 0) String.format(Locale.US, "%d:%02d:%02d", h, m, s) else String.format(Locale.US, "%02d:%02d", m, s)
    }

    /** Minutes and seconds per kilometre or mile. */
    fun pace(secPerKm: Double?, unit: UnitSystem): String {
        if (secPerKm == null || !secPerKm.isFinite() || secPerKm <= 0) return NO_PACE
        val total = (secPerKm * unit.metersPerUnit / 1_000).roundToInt()
        if (total >= 100 * 60) return NO_PACE
        return String.format(Locale.US, "%d:%02d", total / 60, total % 60)
    }

    fun speed(mps: Double, unit: UnitSystem): String = String.format(Locale.US, "%.1f", mps * 3_600 / unit.metersPerUnit)

    fun elevation(meters: Double, unit: UnitSystem): String = unit.elevation(meters).roundToInt().toString()

    fun calories(kcal: Double): String = grouped(kcal.roundToLong())

    fun grouped(value: Long): String = String.format(Locale.US, "%,d", value)

    fun day(date: LocalDate, today: LocalDate = LocalDate.now()): String = if (date.year == today.year) dayFormat.format(date) else dayYearFormat.format(date)
    fun shortDay(date: LocalDate): String = dayFormat.format(date)
    fun dayAndTime(at: LocalDateTime): String = "${dayFormat.format(at)}, ${timeFormat.format(at)}"
    fun time(at: LocalDateTime): String = timeFormat.format(at)
    fun month(month: YearMonth): String = monthFormat.format(month)
    fun shortMonth(date: LocalDate): String = shortMonthFormat.format(date)

    /** "Morning run", "Night ride". */
    fun defaultTitle(type: ActivityType, startedAt: LocalDateTime): String {
        val part = when (startedAt.hour) {
            in 4..11 -> "Morning"
            in 12..16 -> "Afternoon"
            in 17..20 -> "Evening"
            else -> "Night"
        }
        return "$part ${type.noun}"
    }

    fun weight(kg: Double, unit: UnitSystem): String =
        if (unit == UnitSystem.METRIC) "${trim(kg)} kg" else "${trim(kg / UnitSystem.KG_PER_POUND)} lb"

    fun height(cm: Double, unit: UnitSystem): String {
        if (unit == UnitSystem.METRIC) return "${cm.roundToInt()} cm"
        val inches = (cm / UnitSystem.CM_PER_INCH).roundToInt()
        return "${inches / 12}′ ${inches % 12}″"
    }

    private fun trim(v: Double): String {
        val r = (v * 10).roundToInt() / 10.0
        return if (r == floor(r)) r.toInt().toString() else r.toString()
    }
}
