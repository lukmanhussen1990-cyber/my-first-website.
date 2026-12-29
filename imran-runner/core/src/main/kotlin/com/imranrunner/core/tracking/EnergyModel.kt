package com.imranrunner.core.tracking

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.BodyProfile
import com.imranrunner.core.model.Sex

/**
 * Energy expenditure from published equations.
 *
 * - Heart rate available: Keytel et al. (2005), which uses heart rate, weight, age and sex.
 * - On foot otherwise: the ACSM walking and running equations, which use speed, gradient and weight.
 * - Cycling otherwise: MET values from the Compendium of Physical Activities, interpolated by speed.
 */
object EnergyModel {
    private const val KCAL_PER_LITRE_O2 = 5.0
    private const val RESTING_VO2 = 3.5
    private const val KJ_PER_KCAL = 4.184

    /** Fastest walking and slowest running speed in m/min; the equations are blended in between. */
    private const val WALK_LIMIT = 100.0
    private const val RUN_LIMIT = 134.0

    private val cyclingKmh = doubleArrayOf(0.0, 8.9, 15.0, 17.5, 20.9, 24.1, 28.2, 32.2, 40.0)
    private val cyclingMets = doubleArrayOf(1.0, 3.5, 5.8, 6.8, 8.0, 10.0, 12.0, 15.8, 18.0)

    fun kcalPerMinute(
        type: ActivityType,
        speedMps: Double,
        grade: Double,
        body: BodyProfile,
        heartRate: Int? = null,
    ): Double {
        if (heartRate != null && heartRate in 90..210) {
            val fromHeart = fromHeartRate(heartRate, body)
            if (fromHeart > 0) return fromHeart
        }
        val vo2 = when (type) {
            ActivityType.CYCLE -> interpolate(speedMps * 3.6) * RESTING_VO2
            else -> onFoot(speedMps * 60.0, grade.coerceIn(-0.10, 0.25))
        }
        return vo2 * body.weightKg / 1_000.0 * KCAL_PER_LITRE_O2
    }

    /** Oxygen uptake in ml/kg/min. */
    private fun onFoot(metresPerMinute: Double, grade: Double): Double {
        val v = metresPerMinute.coerceAtLeast(0.0)
        val walk = RESTING_VO2 + 0.1 * v + 1.8 * v * grade
        val run = RESTING_VO2 + 0.2 * v + 0.9 * v * grade
        val vo2 = when {
            v <= WALK_LIMIT -> walk
            v >= RUN_LIMIT -> run
            else -> walk + (run - walk) * (v - WALK_LIMIT) / (RUN_LIMIT - WALK_LIMIT)
        }
        return vo2.coerceAtLeast(RESTING_VO2)
    }

    private fun fromHeartRate(bpm: Int, body: BodyProfile): Double {
        val male = (-55.0969 + 0.6309 * bpm + 0.1988 * body.weightKg + 0.2017 * body.ageYears) / KJ_PER_KCAL
        val female = (-20.4022 + 0.4472 * bpm - 0.1263 * body.weightKg + 0.074 * body.ageYears) / KJ_PER_KCAL
        return when (body.sex) {
            Sex.MALE -> male
            Sex.FEMALE -> female
            else -> (male + female) / 2
        }
    }

    private fun interpolate(kmh: Double): Double {
        val i = cyclingKmh.indexOfFirst { it >= kmh }
        if (i <= 0) return if (i == 0) cyclingMets.first() else cyclingMets.last()
        val t = (kmh - cyclingKmh[i - 1]) / (cyclingKmh[i] - cyclingKmh[i - 1])
        return cyclingMets[i - 1] + t * (cyclingMets[i] - cyclingMets[i - 1])
    }
}
