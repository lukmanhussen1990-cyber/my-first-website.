# Line numbers make crash reports readable; names of files stay hidden.
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile

# MapLibre calls these from native code. Its own rules cover the rest.
-keep class org.maplibre.android.** { *; }
-keep class org.maplibre.geojson.** { *; }
-dontwarn org.maplibre.**
-dontwarn com.google.auto.value.**
