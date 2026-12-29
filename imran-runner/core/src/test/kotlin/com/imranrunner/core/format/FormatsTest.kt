package com.imranrunner.core.format

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.UnitSystem.IMPERIAL
import com.imranrunner.core.model.UnitSystem.METRIC
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.YearMonth
import java.util.Locale

class FormatsTest {
    @Test
    fun `distance never shows metres that were not run`() {
        assertEquals("4.99", Formats.distance(4_999.9, METRIC))
        assertEquals("5.00", Formats.distance(5_000.0, METRIC))
        assertEquals("0.00", Formats.distance(0.0, METRIC))
        assertEquals("3.10", Formats.distance(5_000.0, IMPERIAL))
        assertEquals("1.00", Formats.distance(1_609.344, IMPERIAL))
        assertEquals("126.40", Formats.totalDistance(126_400.0, METRIC))
        assertEquals("1234.5", Formats.totalDistance(1_234_567.0, METRIC))
        assertEquals("100", Formats.goalDistance(100_000.0, METRIC))
        assertEquals("21.1", Formats.goalDistance(21_100.0, METRIC))
        assertEquals("26.22", Formats.goalDistance(42_195.0, IMPERIAL))
    }

    @Test
    fun `durations and paces`() {
        assertEquals("00:00", Formats.duration(0))
        assertEquals("25:00", Formats.duration(1_500_000))
        assertEquals("59:59", Formats.duration(3_599_999))
        assertEquals("1:00:00", Formats.duration(3_600_000))
        assertEquals("12:05:09", Formats.duration(43_509_000))
        assertEquals("5:00", Formats.pace(300.0, METRIC))
        assertEquals("8:03", Formats.pace(300.0, IMPERIAL))
        assertEquals("rounds up into the next minute", "6:00", Formats.pace(359.7, METRIC))
        assertEquals("--:--", Formats.pace(null, METRIC))
        assertEquals("--:--", Formats.pace(Double.NaN, METRIC))
        assertEquals("--:--", Formats.pace(9_000.0, METRIC))
        assertEquals("12.0", Formats.speed(3.3333, METRIC))
        assertEquals("7.5", Formats.speed(3.3333, IMPERIAL))
    }

    @Test
    fun `text does not depend on the phone's language`() {
        val before = Locale.getDefault()
        try {
            for (tag in listOf("bn-BD", "ar-EG", "de-DE")) {
                Locale.setDefault(Locale.forLanguageTag(tag))
                assertEquals("3.20", Formats.distance(3_200.0, METRIC))
                assertEquals("25:07", Formats.duration(1_507_000))
                assertEquals("1,240", Formats.calories(1_240.2))
                assertEquals("Tue, Dec 17", Formats.day(LocalDate.of(2024, 12, 17), LocalDate.of(2024, 12, 20)))
            }
        } finally {
            Locale.setDefault(before)
        }
    }

    @Test
    fun `dates and titles`() {
        assertEquals("Tue, Dec 17, 2024", Formats.day(LocalDate.of(2024, 12, 17), LocalDate.of(2025, 1, 1)))
        assertEquals("Tue, Dec 17, 7:24 AM", Formats.dayAndTime(LocalDateTime.of(2024, 12, 17, 7, 24)))
        assertEquals("December 2024", Formats.month(YearMonth.of(2024, 12)))
        assertEquals("Sep 2024", Formats.shortMonth(LocalDate.of(2024, 9, 3)))
        assertEquals("Morning run", Formats.defaultTitle(ActivityType.RUN, LocalDateTime.of(2024, 12, 17, 7, 24)))
        assertEquals("Evening ride", Formats.defaultTitle(ActivityType.CYCLE, LocalDateTime.of(2024, 12, 17, 18, 0)))
        assertEquals("Night walk", Formats.defaultTitle(ActivityType.WALK, LocalDateTime.of(2024, 12, 17, 2, 0)))
    }

    @Test
    fun `body measurements in both systems`() {
        assertEquals("72.5 kg", Formats.weight(72.5, METRIC))
        assertEquals("154.3 lb", Formats.weight(70.0, IMPERIAL))
        assertEquals("175 cm", Formats.height(175.0, METRIC))
        assertEquals("5′ 9″", Formats.height(175.0, IMPERIAL))
        assertEquals("6′ 0″", Formats.height(182.88, IMPERIAL))
    }
}
