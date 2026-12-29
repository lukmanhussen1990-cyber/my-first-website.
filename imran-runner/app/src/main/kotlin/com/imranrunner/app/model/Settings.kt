package com.imranrunner.app.model

import androidx.compose.runtime.Immutable
import com.imranrunner.core.model.BodyProfile
import com.imranrunner.core.model.FitnessLevel
import com.imranrunner.core.model.RunningGoal
import com.imranrunner.core.model.Sex
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.AccuracyMode
import com.imranrunner.core.voice.CoachSettings
import kotlinx.serialization.Serializable

/** Who is running. Everything here stays on the phone. */
@Serializable
@Immutable
data class Profile(
    val name: String = "",
    val birthYear: Int? = null,
    val heightCm: Double = BodyProfile.DEFAULT_HEIGHT_CM,
    val weightKg: Double = BodyProfile.DEFAULT_WEIGHT_KG,
    val sex: Sex? = null,
    val level: FitnessLevel = FitnessLevel.BEGINNER,
    val goals: Set<RunningGoal> = emptySet(),
    /** File name inside the app's private storage, or null for the initials. */
    val photo: String? = null,
    val joinedAtMs: Long = 0,
) {
    fun age(currentYear: Int): Int = birthYear?.let { (currentYear - it).coerceIn(5, 120) } ?: BodyProfile.DEFAULT_AGE
    fun body(currentYear: Int) = BodyProfile(weightKg, heightCm, age(currentYear), sex)
}

@Serializable
@Immutable
data class NotificationSettings(
    val achievements: Boolean = true,
    val weeklySummary: Boolean = true,
    val goalProgress: Boolean = true,
    val reminder: Boolean = false,
    /** 1 is Monday. */
    val reminderDays: Set<Int> = setOf(1, 3, 6),
    val reminderHour: Int = 18,
    val reminderMinute: Int = 0,
)

@Serializable
@Immutable
data class PrivacySettings(
    /** Cut off both ends of a route in shared pictures and GPX files. */
    val hideEnds: Boolean = false,
    val hideRadiusM: Int = 200,
    val mapInShares: Boolean = true,
    val hideFromScreenshots: Boolean = false,
)

@Serializable
@Immutable
data class HeartSensor(val address: String, val name: String)

@Serializable
@Immutable
data class AppSettings(
    val unit: UnitSystem = UnitSystem.METRIC,
    val onboarded: Boolean = false,
    val weeklyGoalM: Double = 20_000.0,
    val monthlyGoalM: Double = 100_000.0,
    val coach: CoachSettings = CoachSettings(),
    val autoPause: Boolean = true,
    val countdownSeconds: Int = 3,
    val keepScreenOn: Boolean = true,
    val vibrateSplits: Boolean = true,
    val vibrateButtons: Boolean = true,
    val accuracy: AccuracyMode = AccuracyMode.HIGH,
    val notifications: NotificationSettings = NotificationSettings(),
    val privacy: PrivacySettings = PrivacySettings(),
    val layers: MapLayers = MapLayers(),
    val heartSensor: HeartSensor? = null,
    val syncHealthConnect: Boolean = false,
    val lastBackupMs: Long = 0,
)
