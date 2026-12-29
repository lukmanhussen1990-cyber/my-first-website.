package com.imranrunner.core.model

import kotlinx.serialization.Serializable

@Serializable
enum class Sex(val label: String) { FEMALE("Female"), MALE("Male"), OTHER("Other") }

@Serializable
enum class FitnessLevel(val label: String, val description: String) {
    BEGINNER("Beginner", "New to running or coming back to it"),
    INTERMEDIATE("Intermediate", "Running most weeks"),
    ADVANCED("Advanced", "Training with a plan"),
    ELITE("Elite", "Racing and chasing times"),
}

@Serializable
enum class RunningGoal(val label: String) {
    GET_FIT("Get fit"),
    LOSE_WEIGHT("Lose weight"),
    RUN_FURTHER("Run further"),
    RUN_FASTER("Run faster"),
    RACE("Train for a race"),
    DE_STRESS("Clear my head"),
}

/** The body measurements that energy and heart-rate estimates depend on. */
@Serializable
data class BodyProfile(
    val weightKg: Double = DEFAULT_WEIGHT_KG,
    val heightCm: Double = DEFAULT_HEIGHT_CM,
    val ageYears: Int = DEFAULT_AGE,
    /** Optional. When absent, estimates use the mean of the two published equations. */
    val sex: Sex? = null,
) {
    /** Tanaka, Monahan & Seals (2001): 208 − 0.7 × age. */
    val maxHeartRate: Int get() = (208 - 0.7 * ageYears).toInt()

    companion object {
        const val DEFAULT_WEIGHT_KG = 70.0
        const val DEFAULT_HEIGHT_CM = 170.0
        const val DEFAULT_AGE = 30
    }
}
