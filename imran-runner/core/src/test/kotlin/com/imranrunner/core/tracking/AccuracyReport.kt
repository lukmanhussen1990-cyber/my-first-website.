package com.imranrunner.core.tracking

import com.imranrunner.core.model.ActivityType
import org.junit.Test

/** Prints how far the engine is from the truth. The limits themselves are asserted in [TrackingAccuracyTest]. */
class AccuracyReport {
    @Test
    fun print() {
        val run = EngineConfig()
        val walk = EngineConfig(activity = ActivityType.WALK)
        val ride = EngineConfig(activity = ActivityType.CYCLE)
        val rows = listOf(
            Triple("5 km straight", { Route.straight(5_000.0, 3.33) }, run),
            Triple("5 km track", { Route.track(12.5, 3.33) }, run),
            Triple("5 km city blocks", { Route.cityBlocks(50, 100.0, 3.33) }, run),
            Triple("5 km park loop", { Route.parkLoop(5_000.0, 3.0) }, run),
            Triple("3 km easy jog", { Route.parkLoop(3_000.0, 2.2) }, run),
            Triple("2 km walk", { Route.parkLoop(2_000.0, 1.35) }, walk),
            Triple("15 km ride", { Route.parkLoop(15_000.0, 7.0) }, ride),
        )
        val models = listOf(GpsModel.OPEN_SKY, GpsModel.SUBURB, GpsModel.CITY, GpsModel.NO_SPEED)
        println("DISTANCE ERROR % over 20 GPS histories")
        for ((name, route, config) in rows) for (m in models) {
            val e = ErrorSummary((1L..20L).map { simulate(route(), m, it, config).distanceErrorPercent })
            println("%-18s %-11s %s".format(name, m.name, e))
        }
    }
}
