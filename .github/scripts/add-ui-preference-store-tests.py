from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_file = root / "app/src/test/java/com/example/ecgsimulator/EcgUiPreferenceStoreTest.kt"
test_file.parent.mkdir(parents=True, exist_ok=True)

content = r'''package com.example.ecgsimulator

import android.content.SharedPreferences
import java.lang.reflect.InvocationHandler
import java.lang.reflect.Proxy
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgUiPreferenceStoreTest {
    private fun store(values: MutableMap<String, Any?> = mutableMapOf()): EcgUiPreferenceStore {
        val handler = InvocationHandler { _, method, args ->
            val key = args?.firstOrNull() as? String
            when (method.name) {
                "getString" -> values[key] as? String ?: args?.getOrNull(1) as? String
                "getBoolean" -> values[key] as? Boolean ?: args?.getOrNull(1) as? Boolean ?: false
                "getLong" -> values[key] as? Long ?: args?.getOrNull(1) as? Long ?: 0L
                "getStringSet" -> (values[key] as? Set<*>)?.filterIsInstance<String>()?.toMutableSet()
                    ?: args?.getOrNull(1) as? MutableSet<String>
                "contains" -> values.containsKey(key)
                "toString" -> "TestSharedPreferences"
                "hashCode" -> System.identityHashCode(values)
                "equals" -> false
                else -> null
            }
        }
        val preferences = Proxy.newProxyInstance(
            SharedPreferences::class.java.classLoader,
            arrayOf(SharedPreferences::class.java),
            handler
        ) as SharedPreferences
        return EcgUiPreferenceStore(preferences)
    }

    @Test
    fun absentValuesUseBackwardCompatibleDefaults() {
        val store = store()
        assertTrue(store.readRunning())
        assertEquals(0L, store.readSimulationTimeMs())
        assertFalse(store.readTvMode())
        assertEquals(DisplayStyle.MONITOR, store.readDisplayStyle())
        assertTrue(store.readTvShowAllLeads())
        assertEquals("", store.readTvLocalizationId())
        assertEquals("II", store.readLead(EcgPreferenceKeys.UI_SELECTED_LEAD, "II", listOf("I", "II")))
        assertEquals("Русский", store.readLanguage(listOf("Русский", "English")))
    }

    @Test
    fun invalidLeadAndLanguageValuesFallBackSafely() {
        val values = mutableMapOf<String, Any?>(
            EcgPreferenceKeys.UI_SELECTED_LEAD to "INVALID",
            EcgPreferenceKeys.LANGUAGE to "Unknown"
        )
        val store = store(values)
        assertEquals("II", store.readLead(EcgPreferenceKeys.UI_SELECTED_LEAD, "II", listOf("I", "II")))
        assertEquals("Русский", store.readLanguage(listOf("Русский", "English")))
    }

    @Test
    fun negativeSimulationTimeIsClampedToZero() {
        val store = store(mutableMapOf(EcgPreferenceKeys.UI_SIMULATION_TIME_MS to -250L))
        assertEquals(0L, store.readSimulationTimeMs())
    }

    @Test
    fun invalidDisplayStyleFallsBackToMonitor() {
        val store = store(mutableMapOf(EcgPreferenceKeys.UI_DISPLAY_STYLE to "NOT_A_STYLE"))
        assertEquals(DisplayStyle.MONITOR, store.readDisplayStyle())
    }

    @Test
    fun metricIdsAreCopiedAndDefaultsAreUsedWhenMissing() {
        val defaults = setOf("HR", "QT")
        assertEquals(defaults, store().readMetricIds(defaults))

        val stored = mutableSetOf("HR", "QRS")
        val result = store(mutableMapOf(EcgPreferenceKeys.MAIN_METRIC_IDS to stored))
            .readMetricIds(defaults)
        stored.add("QT")
        assertEquals(setOf("HR", "QRS"), result)
    }
}
'''
test_file.write_text(content, encoding="utf-8")
print(f"Wrote {test_file}")
