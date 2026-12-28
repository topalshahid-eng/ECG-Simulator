from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_dir = root / "app/src/test/java/com/example/ecgsimulator"
test_dir.mkdir(parents=True, exist_ok=True)
target = test_dir / "EcgUiPreferenceStoreWriteTest.kt"

content = r"""package com.example.ecgsimulator

import android.content.SharedPreferences
import java.lang.reflect.InvocationHandler
import java.lang.reflect.Proxy
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgUiPreferenceStoreWriteTest {
    private fun storeAndValues(): Pair<EcgUiPreferenceStore, MutableMap<String, Any?>> {
        val values = mutableMapOf<String, Any?>()
        lateinit var editor: SharedPreferences.Editor
        val editorHandler = InvocationHandler { _, method, args ->
            val key = args?.getOrNull(0) as? String
            when (method.name) {
                "putString", "putBoolean", "putLong" -> {
                    values[key!!] = args!![1]
                    editor
                }
                "putStringSet" -> {
                    values[key!!] = (args!![1] as? Set<*>)?.filterIsInstance<String>()?.toMutableSet()
                    editor
                }
                "remove" -> { values.remove(key); editor }
                "clear" -> { values.clear(); editor }
                "apply" -> null
                "commit" -> true
                "toString" -> "TestSharedPreferencesEditor"
                "hashCode" -> System.identityHashCode(values)
                "equals" -> false
                else -> null
            }
        }
        editor = Proxy.newProxyInstance(
            SharedPreferences.Editor::class.java.classLoader,
            arrayOf(SharedPreferences.Editor::class.java),
            editorHandler
        ) as SharedPreferences.Editor

        val preferencesHandler = InvocationHandler { _, method, args ->
            val key = args?.getOrNull(0) as? String
            when (method.name) {
                "edit" -> editor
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
            preferencesHandler
        ) as SharedPreferences
        return EcgUiPreferenceStore(preferences) to values
    }

    @Test
    fun individualWritesPersistAndCanBeReadBack() {
        val (store, _) = storeAndValues()
        store.writeRunning(false)
        store.writeTvMode(true)
        store.writeDisplayStyle(DisplayStyle.PAPER)
        store.writeSelectedLead("V1")
        store.writeTvSelectedLead("V7")
        store.writeTvShowAllLeads(false)
        store.writeTvLocalizationId("preset-3")
        store.writeLanguage("English")
        store.writeSimulationTimeMs(12345L)

        assertEquals(false, store.readRunning())
        assertEquals(true, store.readTvMode())
        assertEquals(DisplayStyle.PAPER, store.readDisplayStyle())
        assertEquals("V1", store.readLead(EcgPreferenceKeys.UI_SELECTED_LEAD, "II", listOf("II", "V1")))
        assertEquals("V7", store.readLead(EcgPreferenceKeys.UI_TV_SELECTED_LEAD, "II", listOf("II", "V7")))
        assertEquals(false, store.readTvShowAllLeads())
        assertEquals("preset-3", store.readTvLocalizationId())
        assertEquals("English", store.readLanguage(listOf("Русский", "English")))
        assertEquals(12345L, store.readSimulationTimeMs())
    }

    @Test
    fun metricWritesDefensivelyCopyTheCallerSet() {
        val (store, _) = storeAndValues()
        val selected = mutableSetOf("HR", "QT")
        store.writeMetricIds(selected)
        selected.add("QRS")

        assertEquals(setOf("HR", "QT"), store.readMetricIds(emptySet()))
    }

    @Test
    fun lifecycleWriteCommitsOneConsistentStateAndClampsTime() {
        val (store, values) = storeAndValues()
        assertTrue(store.writeLifecycleState(false, -900L, true, DisplayStyle.PAPER, "V2"))

        assertEquals(false, store.readRunning())
        assertEquals(0L, store.readSimulationTimeMs())
        assertEquals(true, store.readTvMode())
        assertEquals(DisplayStyle.PAPER, store.readDisplayStyle())
        assertEquals("V2", store.readLead(EcgPreferenceKeys.UI_SELECTED_LEAD, "II", listOf("II", "V2")))
        assertEquals(5, values.size)
    }

    @Test
    fun simulationTimeWriteClampsNegativeValues() {
        val (store, _) = storeAndValues()
        store.writeSimulationTimeMs(-1L)
        assertEquals(0L, store.readSimulationTimeMs())
    }
}
"""
if target.exists() and target.read_text(encoding="utf-8") == content:
    print("Preference write regression tests already present.")
else:
    target.write_text(content, encoding="utf-8")
    print("Added four preference write and lifecycle regression tests.")
