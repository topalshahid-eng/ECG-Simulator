from pathlib import Path

ROOT = Path("source-project")
BASE = ROOT / "app/src/main/java/com/example/ecgsimulator"
TESTS = ROOT / "app/src/test/java/com/example/ecgsimulator"
BUILD = ROOT / "app/build.gradle.kts"

localization = BASE / "EcgLocalization.kt"
source = localization.read_text()
marker = "internal fun tr(s: String, lang: String): String {"
if source.count(marker) != 1:
    raise SystemExit("Expected unique tr() declaration")
helper = """// CI-facing audit for all phrases registered in the translation catalogues.
// Missing entries remain visible to tests instead of silently falling back to Russian.
internal fun localizationMissingCatalogueEntries(language: String): Set<String> {
    val entries = EN_TRANSLATIONS.keys + AZ_TRANSLATIONS.keys +
        KA_TRANSLATIONS.keys + TEACHING_TRANSLATIONS.keys
    return entries.filterTo(sortedSetOf()) { key ->
        when (language) {
            "English" -> EN_TRANSLATIONS[key] == null && TEACHING_TRANSLATIONS[key]?.getOrNull(0) == null
            "Azərbaycan dili" -> AZ_TRANSLATIONS[key] == null && TEACHING_TRANSLATIONS[key]?.getOrNull(1) == null
            "ქართული" -> KA_TRANSLATIONS[key] == null && TEACHING_TRANSLATIONS[key]?.getOrNull(2) == null
            else -> false
        }
    }
}

"""
localization.write_text(source.replace(marker, helper + marker, 1))

test = TESTS / "EcgLocalizationCompletenessTest.kt"
if test.exists():
    raise SystemExit("Localization completeness test already exists")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test

class EcgLocalizationCompletenessTest {
    @Test
    fun everyRegisteredPhraseHasEnglishTranslationOrTeachingFallback() {
        val missing = localizationMissingCatalogueEntries("English")
        assertTrue("Missing English translations: ${missing.joinToString()}", missing.isEmpty())
    }

    @Test
    fun everyRegisteredPhraseHasAzerbaijaniTranslationOrTeachingFallback() {
        val missing = localizationMissingCatalogueEntries("Azərbaycan dili")
        assertTrue("Missing Azerbaijani translations: ${missing.joinToString()}", missing.isEmpty())
    }

    @Test
    fun everyRegisteredPhraseHasGeorgianTranslationOrTeachingFallback() {
        val missing = localizationMissingCatalogueEntries("ქართული")
        assertTrue("Missing Georgian translations: ${missing.joinToString()}", missing.isEmpty())
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 367' not in build or 'versionName = "1.1.257"' not in build:
    raise SystemExit("Expected source version 1.1.257/367")
BUILD.write_text(build.replace("versionCode = 367", "versionCode = 368", 1).replace(
    'versionName = "1.1.257"', 'versionName = "1.1.258"', 1
))
print("Added catalogue completeness helper and three language tests; version 1.1.258/368.")
