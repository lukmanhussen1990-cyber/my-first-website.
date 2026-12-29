package com.imranrunner.app.ui.screens

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.imranrunner.app.model.PermissionItem
import com.imranrunner.app.model.PermissionKind
import com.imranrunner.app.model.Profile
import com.imranrunner.app.ui.components.AppTextField
import com.imranrunner.app.ui.components.BarIcon
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.Chip
import com.imranrunner.app.ui.components.ChoiceCard
import com.imranrunner.app.ui.components.WheelPicker
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.PlatformBackHandler
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.keyboardInset
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.FitnessLevel
import com.imranrunner.core.model.RunningGoal
import com.imranrunner.core.model.Sex
import com.imranrunner.core.model.UnitSystem
import kotlin.math.roundToInt

enum class OnboardingStep(val title: String, val body: String) {
    NAME("What should we call you?", "Your profile stays on this phone. There is no account."),
    UNITS("Kilometres or miles?", "You can switch at any time, also for runs you have already saved."),
    BODY("About you", "Weight, height and age make the calorie estimate realistic. Gender is optional."),
    LEVEL("How fit are you today?", "This sets your first weekly goal. You can change it whenever you like."),
    GOALS("What are you running for?", "Pick as many as you like."),
    PERMISSIONS("Before the first run", "IMRAN RUNNER needs your location to record. The rest is up to you."),
}

@Immutable
data class OnboardingDraft(val step: OnboardingStep = OnboardingStep.NAME, val profile: Profile = Profile(), val unit: UnitSystem = UnitSystem.METRIC)

/** A starting point per level, in metres per week. */
fun suggestedWeeklyGoal(level: FitnessLevel, unit: UnitSystem): Double = unit.toMeters(
    when (level) {
        FitnessLevel.BEGINNER -> 10.0
        FitnessLevel.INTERMEDIATE -> 20.0
        FitnessLevel.ADVANCED -> 40.0
        FitnessLevel.ELITE -> 70.0
    } * if (unit == UnitSystem.METRIC) 1.0 else 0.6,
)

@Composable
fun OnboardingScreen(draft: OnboardingDraft, currentYear: Int, permissions: List<PermissionItem>, onDraft: (OnboardingDraft) -> Unit, onAllow: (PermissionKind) -> Unit, onExit: () -> Unit, onDone: () -> Unit) {
    val steps = OnboardingStep.entries
    val step = draft.step
    fun back() = if (step == steps.first()) onExit() else onDraft(draft.copy(step = steps[step.ordinal - 1]))
    val ready = step != OnboardingStep.NAME || draft.profile.name.isNotBlank()
    fun next() = when {
        !ready -> Unit
        step == steps.last() -> onDone()
        else -> onDraft(draft.copy(step = steps[step.ordinal + 1], profile = draft.profile.copy(name = draft.profile.name.trim())))
    }
    PlatformBackHandler(true) { back() }
    Column(Modifier.fillMaxSize().background(Palette.Background).topInset().keyboardInset(), horizontalAlignment = Alignment.CenterHorizontally) {
        Row(Modifier.widthIn(max = 560.dp).fillMaxWidth().height(56.dp).padding(start = 6.dp, end = 22.dp), verticalAlignment = Alignment.CenterVertically) {
            BarIcon(AppIcons.ArrowLeft, "Back", { back() })
            Row(Modifier.weight(1f).padding(start = 8.dp).semantics { stateDescription = "Step ${step.ordinal + 1} of ${steps.size}" }, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                steps.forEach { s -> Box(Modifier.weight(1f).height(4.dp).clip(Shape.Pill).background(if (s <= step) Palette.Lime else Color(0xFF3A3A3A))) }
            }
        }
        AnimatedContent(
            step,
            Modifier.widthIn(max = 560.dp).fillMaxWidth().weight(1f),
            transitionSpec = {
                val forward = if (targetState > initialState) 1 else -1
                (slideInHorizontally(tween(260)) { it / 5 * forward } + fadeIn(tween(220))) togetherWith (slideOutHorizontally(tween(220)) { -it / 5 * forward } + fadeOut(tween(140)))
            },
        ) { shown ->
            Column(Modifier.fillMaxHeight().verticalScroll(rememberScrollState()).padding(horizontal = 22.dp)) {
                Text(shown.title, Modifier.padding(top = 18.dp).semantics { heading() }, style = AppType.screenTitle)
                Text(shown.body, Modifier.padding(top = 8.dp, bottom = 24.dp), style = AppType.body, color = Palette.TextSecondary)
                when (shown) {
                    OnboardingStep.NAME -> AppTextField(
                        draft.profile.name, { onDraft(draft.copy(profile = draft.profile.copy(name = it))) }, "Your name", placeholder = "Your first name", maxLength = 24, large = true,
                        keyboard = KeyboardOptions(capitalization = KeyboardCapitalization.Words, imeAction = ImeAction.Next), actions = KeyboardActions { next() },
                    )
                    OnboardingStep.UNITS -> Stack {
                        ChoiceCard("Kilometres", draft.unit == UnitSystem.METRIC, { onDraft(draft.copy(unit = UnitSystem.METRIC)) }, body = "km, min/km, kg and cm", icon = AppIcons.Ruler)
                        ChoiceCard("Miles", draft.unit == UnitSystem.IMPERIAL, { onDraft(draft.copy(unit = UnitSystem.IMPERIAL)) }, body = "mi, min/mi, lb and ft", icon = AppIcons.Ruler)
                    }
                    OnboardingStep.BODY -> BodyFields(draft.profile, draft.unit, currentYear) { onDraft(draft.copy(profile = it)) }
                    OnboardingStep.LEVEL -> Stack {
                        FitnessLevel.entries.forEach { l ->
                            ChoiceCard(l.label, draft.profile.level == l, { onDraft(draft.copy(profile = draft.profile.copy(level = l))) }, body = "${l.description}. ${Formats.goalDistance(suggestedWeeklyGoal(l, draft.unit), draft.unit)} ${draft.unit.distanceLabel} a week", icon = AppIcons.Runner)
                        }
                    }
                    OnboardingStep.GOALS -> Stack {
                        RunningGoal.entries.forEach { g ->
                            val on = g in draft.profile.goals
                            ChoiceCard(g.label, on, { onDraft(draft.copy(profile = draft.profile.copy(goals = if (on) draft.profile.goals - g else draft.profile.goals + g))) }, icon = goalIcon(g), multiple = true)
                        }
                    }
                    OnboardingStep.PERMISSIONS -> Stack { permissions.forEach { PermissionCard(it, onAllow) } }
                }
                Box(Modifier.height(20.dp))
            }
        }
        Column(Modifier.widthIn(max = 560.dp).fillMaxWidth().bottomInset().padding(horizontal = 22.dp, vertical = 16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            val missing = step == steps.last() && permissions.any { it.kind.required && !it.isFine }
            if (missing) Text("You can look around without location, but not record a run.", Modifier.padding(bottom = 10.dp), style = AppType.small, color = Palette.TextSecondary, textAlign = TextAlign.Center)
            BigButton(if (step == steps.last()) "LET'S RUN" else "CONTINUE", { next() }, Modifier.fillMaxWidth(), enabled = ready)
        }
    }
}

private fun goalIcon(goal: RunningGoal) = when (goal) {
    RunningGoal.GET_FIT -> AppIcons.HeartPulse
    RunningGoal.LOSE_WEIGHT -> AppIcons.Scale
    RunningGoal.RUN_FURTHER -> AppIcons.Road
    RunningGoal.RUN_FASTER -> AppIcons.Bolt
    RunningGoal.RACE -> AppIcons.Flag
    RunningGoal.DE_STRESS -> AppIcons.Sun
}

@Composable
private fun Stack(content: @Composable ColumnScope.() -> Unit) = Column(verticalArrangement = Arrangement.spacedBy(10.dp), content = content)

private val Ages = 10..100
private val HeightsCm = 120..220
private val HeightsIn = 48..86
private val WeightsKg = 30..200
private val WeightsLb = 66..440

/** Three wheels and the optional gender, shared by onboarding and the profile editor. */
@OptIn(ExperimentalFoundationApi::class, ExperimentalLayoutApi::class)
@Composable
fun BodyFields(profile: Profile, unit: UnitSystem, currentYear: Int, onChange: (Profile) -> Unit) {
    val metric = unit == UnitSystem.METRIC
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Wheel("AGE", Modifier.weight(1f)) {
            WheelPicker(Ages.count(), profile.age(currentYear) - Ages.first, { onChange(profile.copy(birthYear = currentYear - (it + Ages.first))) }, { "${it + Ages.first}" }, "Age")
        }
        Wheel("HEIGHT", Modifier.weight(1.1f)) {
            if (metric) WheelPicker(HeightsCm.count(), profile.heightCm.roundToInt() - HeightsCm.first, { onChange(profile.copy(heightCm = (it + HeightsCm.first).toDouble())) }, { "${it + HeightsCm.first} cm" }, "Height")
            else WheelPicker(HeightsIn.count(), (profile.heightCm / UnitSystem.CM_PER_INCH).roundToInt() - HeightsIn.first, { onChange(profile.copy(heightCm = (it + HeightsIn.first) * UnitSystem.CM_PER_INCH)) }, { (it + HeightsIn.first).let { i -> "${i / 12}′ ${i % 12}″" } }, "Height")
        }
        Wheel("WEIGHT", Modifier.weight(1.1f)) {
            if (metric) WheelPicker(WeightsKg.count(), profile.weightKg.roundToInt() - WeightsKg.first, { onChange(profile.copy(weightKg = (it + WeightsKg.first).toDouble())) }, { "${it + WeightsKg.first} kg" }, "Weight")
            else WheelPicker(WeightsLb.count(), (profile.weightKg / UnitSystem.KG_PER_POUND).roundToInt() - WeightsLb.first, { onChange(profile.copy(weightKg = (it + WeightsLb.first) * UnitSystem.KG_PER_POUND)) }, { "${it + WeightsLb.first} lb" }, "Weight")
        }
    }
    Text("Gender, optional", Modifier.padding(top = 22.dp, bottom = 10.dp), style = AppType.rowTitle)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        (Sex.entries + null).forEach { s -> Chip(s?.label ?: "Rather not say", profile.sex == s, { onChange(profile.copy(sex = s)) }) }
    }
}

@Composable
private fun Wheel(label: String, modifier: Modifier, wheel: @Composable () -> Unit) {
    Column(modifier.clip(Shape.Card).background(Palette.Card).padding(vertical = 12.dp, horizontal = 6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text(label, Modifier.padding(bottom = 6.dp), style = AppType.label.copy(fontSize = AppType.tiny.fontSize * 1.2f), color = Palette.TextSecondary)
        wheel()
    }
}
