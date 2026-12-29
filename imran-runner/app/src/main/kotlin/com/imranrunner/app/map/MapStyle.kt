package com.imranrunner.app.map

import com.imranrunner.app.model.MapLayers
import com.imranrunner.app.model.MapLook
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonArrayBuilder
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObjectBuilder
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import kotlinx.serialization.json.putJsonObject

/**
 * The app's own dark map, drawn from OpenStreetMap data that OpenFreeMap serves without an account or key.
 * The style lives inside the app, so nothing but map tiles and letters is ever downloaded.
 */
object MapStyle {
    const val TILES = "https://tiles.openfreemap.org/planet"
    const val GLYPHS = "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf"
    const val TERRAIN = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png"
    const val ATTRIBUTION = "© OpenFreeMap © OpenMapTiles © OpenStreetMap contributors"
    const val WEBSITE = "https://openfreemap.org"

    /** New layers go below the first label, so street names stay readable on top of a route. */
    const val FIRST_LABEL = "label-water"

    private class Colors(
        val land: String, val block: String, val green: String, val water: String, val waterLine: String, val building: String, val buildingTop: String,
        val casing: String, val minor: String, val medium: String, val major: String, val motorway: String, val path: String, val rail: String, val border: String,
        val label: String, val strongLabel: String, val halo: String, val shade: String, val shadeLight: String,
    )

    private val dark = Colors(
        land = "#1B1C1E", block = "#1F2022", green = "#1C201E", water = "#101316", waterLine = "#14181B", building = "#222326", buildingTop = "#2A2B2E",
        casing = "#151618", minor = "#2E3033", medium = "#36383C", major = "#404347", motorway = "#4A4D52", path = "#4B5046", rail = "#2A2B2E", border = "#4A4C50",
        label = "#85888D", strongLabel = "#A9ACB1", halo = "#17181A", shade = "#050506", shadeLight = "#3A3C40",
    )

    private val contrast = Colors(
        land = "#101113", block = "#16181A", green = "#142016", water = "#0B2030", waterLine = "#12304A", building = "#1D1F22", buildingTop = "#2B2E32",
        casing = "#0A0A0B", minor = "#4B4F55", medium = "#666B72", major = "#868C95", motorway = "#A3AAB4", path = "#7F9A4B", rail = "#3B3E43", border = "#7B7F86",
        label = "#C3C7CD", strongLabel = "#FFFFFF", halo = "#050506", shade = "#000000", shadeLight = "#565A60",
    )

    fun json(layers: MapLayers): String {
        val c = if (layers.style == MapLook.CONTRAST) contrast else dark
        return buildJsonObject {
            put("version", 8)
            put("name", "IMRAN RUNNER ${layers.style.name.lowercase()}")
            put("glyphs", GLYPHS)
            putJsonObject("sources") {
                putJsonObject("map") {
                    put("type", "vector")
                    put("url", TILES)
                    put("attribution", ATTRIBUTION)
                }
                if (layers.terrain) {
                    putJsonObject("hills") {
                        put("type", "raster-dem")
                        putJsonArray("tiles") { add(JsonPrimitive(TERRAIN)) }
                        put("encoding", "terrarium")
                        put("tileSize", 256)
                        put("maxzoom", 13)
                        put("attribution", "Terrain: Mapzen, USGS, SRTM and others")
                    }
                }
            }
            put("layers", buildJsonArray { ground(c, layers); roads(c, layers); labels(c, layers) })
        }.toString()
    }

    private fun JsonArrayBuilder.ground(c: Colors, layers: MapLayers) {
        layer("land", "background") { paint { put("background-color", c.land) } }
        fill("block", "landuse", c.block, isOneOf("class", "residential", "commercial", "industrial", "retail", "school", "university", "hospital", "stadium"), from = 11.0)
        fill("green", "landcover", c.green, isOneOf("class", "wood", "grass", "farmland"), from = 8.0)
        fill("park", "park", c.green, null, from = 9.0)
        fill("pitch", "landuse", c.green, isOneOf("class", "pitch", "track", "cemetery", "playground"), from = 13.0)
        if (layers.terrain) {
            layer("hillshade", "hillshade", "hills") {
                paint {
                    put("hillshade-shadow-color", c.shade)
                    put("hillshade-highlight-color", c.shadeLight)
                    put("hillshade-accent-color", c.shade)
                    put("hillshade-exaggeration", 0.55)
                }
            }
        }
        fill("water", "water", c.water, listOf("!=", listOf("get", "brunnel"), "tunnel"))
        line("river", "waterway", c.waterLine, listOf("!=", listOf("get", "brunnel"), "tunnel"), widths = listOf(8 to 0.6, 13 to 1.6, 17 to 5.0), from = 8.0)
        if (layers.buildings) {
            layer("building-3d", "fill-extrusion", "map", "building", 14.0) {
                paint {
                    put("fill-extrusion-color", c.buildingTop)
                    put("fill-extrusion-height", json(listOf("coalesce", listOf("get", "render_height"), 4)))
                    put("fill-extrusion-base", json(listOf("coalesce", listOf("get", "render_min_height"), 0)))
                    put("fill-extrusion-opacity", 0.75)
                }
            }
        } else {
            fill("building", "building", c.building, null, from = 14.0)
        }
    }

    private fun JsonArrayBuilder.roads(c: Colors, layers: MapLayers) {
        val road = "transportation"
        fun kind(vararg classes: String) = listOf("all", isOneOf("class", *classes), listOf("!=", listOf("get", "brunnel"), "tunnel"))
        val minor = kind("minor", "service")
        val medium = kind("tertiary", "secondary")
        val major = kind("primary", "trunk")
        val motorway = kind("motorway")
        line("tunnel", road, c.minor, listOf("all", isOneOf("class", "minor", "tertiary", "secondary", "primary", "trunk", "motorway"), listOf("==", listOf("get", "brunnel"), "tunnel")), listOf(12 to 0.8, 16 to 5.0), from = 12.0, opacity = 0.45)
        line("rail", road, c.rail, isOneOf("class", "rail", "transit"), listOf(11 to 0.5, 16 to 1.8), from = 11.0)
        if (layers.paths) {
            line("path", road, c.path, isOneOf("class", "path", "track", "pedestrian"), listOf(13 to 0.9, 16 to 2.0, 18 to 3.6), from = 12.5, dash = listOf(2.4, 1.3))
        } else {
            line("path", road, c.minor, isOneOf("class", "path", "track", "pedestrian"), listOf(14 to 0.6, 18 to 2.2), from = 14.5)
        }
        line("minor-edge", road, c.casing, minor, listOf(13 to 1.8, 16 to 8.0, 18 to 17.0), from = 13.0)
        line("medium-edge", road, c.casing, medium, listOf(11 to 1.8, 14 to 5.0, 18 to 24.0), from = 11.0)
        line("major-edge", road, c.casing, major, listOf(8 to 1.4, 12 to 4.0, 18 to 29.0), from = 8.0)
        line("motorway-edge", road, c.casing, motorway, listOf(6 to 1.2, 12 to 5.0, 18 to 33.0), from = 6.0)
        line("minor", road, c.minor, minor, listOf(12 to 0.5, 14 to 1.8, 16 to 5.5, 18 to 13.0), from = 12.0)
        line("medium", road, c.medium, medium, listOf(9 to 0.6, 12 to 1.6, 14 to 3.4, 18 to 19.0), from = 9.0)
        line("major", road, c.major, major, listOf(6 to 0.6, 10 to 1.5, 14 to 4.6, 18 to 23.0), from = 6.0)
        line("motorway", road, c.motorway, motorway, listOf(4 to 0.6, 10 to 2.0, 14 to 5.6, 18 to 26.0), from = 4.0)
        line("border", "boundary", c.border, listOf("all", listOf("<=", listOf("get", "admin_level"), 2), listOf("!=", listOf("get", "maritime"), 1)), listOf(3 to 0.6, 10 to 1.6), dash = listOf(3.0, 2.0))
    }

    private fun JsonArrayBuilder.labels(c: Colors, layers: MapLayers) {
        val shown = layers.labels
        text(FIRST_LABEL, "water_name", c.label, c.halo, shown, listOf(10 to 11.0, 16 to 14.0), from = 10.0, italic = true)
        text("label-park", "park", c.label, c.halo, shown, listOf(13 to 11.0, 17 to 14.0), from = 13.0, filter = listOf("==", listOf("get", "rank"), 1))
        text("label-street", "transportation_name", c.label, c.halo, shown, listOf(13 to 10.0, 17 to 13.0), from = 13.0, alongLine = true, filter = isOneOf("class", "minor", "service", "tertiary", "secondary", "primary", "trunk", "motorway"))
        text("label-area", "place", c.label, c.halo, shown, listOf(11 to 10.5, 15 to 13.0), from = 11.0, upper = true, filter = isOneOf("class", "suburb", "neighbourhood", "quarter", "hamlet"))
        text("label-town", "place", c.strongLabel, c.halo, shown, listOf(8 to 11.0, 13 to 16.0), from = 7.0, filter = isOneOf("class", "town", "village"))
        text("label-city", "place", c.strongLabel, c.halo, shown, listOf(4 to 11.0, 10 to 18.0), from = 3.0, bold = true, filter = isOneOf("class", "city"))
        text("label-country", "place", c.strongLabel, c.halo, shown, listOf(2 to 11.0, 6 to 17.0), upper = true, bold = true, filter = isOneOf("class", "country"), to = 7.0)
    }

    // region Small helpers that keep the lists above readable

    private fun JsonArrayBuilder.layer(id: String, type: String, source: String? = null, sourceLayer: String? = null, from: Double? = null, to: Double? = null, body: JsonObjectBuilder.() -> Unit) {
        add(
            buildJsonObject {
                put("id", id)
                put("type", type)
                source?.let { put("source", it) }
                sourceLayer?.let { put("source-layer", it) }
                from?.let { put("minzoom", it) }
                to?.let { put("maxzoom", it) }
                body()
            },
        )
    }

    private fun JsonObjectBuilder.paint(body: JsonObjectBuilder.() -> Unit) = put("paint", buildJsonObject(body))
    private fun JsonObjectBuilder.layout(body: JsonObjectBuilder.() -> Unit) = put("layout", buildJsonObject(body))

    private fun JsonArrayBuilder.fill(id: String, sourceLayer: String, color: String, filter: List<Any>?, from: Double? = null) = layer(id, "fill", "map", sourceLayer, from) {
        filter?.let { put("filter", json(it)) }
        paint { put("fill-color", color) }
    }

    private fun JsonArrayBuilder.line(id: String, sourceLayer: String, color: String, filter: List<Any>?, widths: List<Pair<Int, Double>>, from: Double? = null, dash: List<Double>? = null, opacity: Double? = null) =
        layer(id, "line", "map", sourceLayer, from) {
            filter?.let { put("filter", json(it)) }
            layout {
                put("line-cap", if (dash == null) "round" else "butt")
                put("line-join", "round")
            }
            paint {
                put("line-color", color)
                put("line-width", json(byZoom(widths, 1.4)))
                dash?.let { put("line-dasharray", json(it)) }
                opacity?.let { put("line-opacity", it) }
            }
        }

    private fun JsonArrayBuilder.text(
        id: String, sourceLayer: String, color: String, halo: String, shown: Boolean, sizes: List<Pair<Int, Double>>, from: Double? = null, to: Double? = null, filter: List<Any>? = null,
        alongLine: Boolean = false, upper: Boolean = false, bold: Boolean = false, italic: Boolean = false,
    ) = layer(id, "symbol", "map", sourceLayer, from, to) {
        filter?.let { put("filter", json(it)) }
        layout {
            put("visibility", if (shown) "visible" else "none")
            put("text-field", json(listOf("coalesce", listOf("get", "name:en"), listOf("get", "name:latin"), listOf("get", "name"))))
            putJsonArray("text-font") { add(JsonPrimitive(if (bold) "Noto Sans Bold" else if (italic) "Noto Sans Italic" else "Noto Sans Regular")) }
            put("text-size", json(byZoom(sizes, 1.0)))
            if (upper) {
                put("text-transform", "uppercase")
                put("text-letter-spacing", 0.08)
            }
            if (alongLine) {
                put("symbol-placement", "line")
                put("symbol-spacing", 320)
            } else {
                put("text-max-width", 7)
            }
            put("text-padding", 6)
        }
        paint {
            put("text-color", color)
            put("text-halo-color", halo)
            put("text-halo-width", 1.3)
        }
    }

    private fun isOneOf(property: String, vararg values: String): List<Any> = listOf("match", listOf("get", property), values.toList().let { Literal(it) }, true, false)
    private class Literal(val values: List<String>)

    private fun byZoom(stops: List<Pair<Int, Double>>, base: Double): List<Any> =
        listOf<Any>("interpolate", if (base == 1.0) listOf("linear") else listOf("exponential", base), listOf("zoom")) + stops.flatMap { listOf(it.first, it.second) }

    private fun json(value: Any): JsonElement = when (value) {
        is List<*> -> JsonArray(value.map { json(it!!) })
        is Literal -> JsonArray(value.values.map(::JsonPrimitive))
        is String -> JsonPrimitive(value)
        is Number -> JsonPrimitive(value)
        is Boolean -> JsonPrimitive(value)
        else -> error("Not a style value: $value")
    }

    // endregion
}
