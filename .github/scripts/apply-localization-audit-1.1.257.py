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
helper = """// CI-facing audit: every source phrase registered in a translation catalogue
// must resolve for each supported non-Russian language, including teaching terms.
internal fun localizationMissingCatalogueEntries(language: String): Set<String> {
    val entries = when (language) {
        "English" -> EN_TRANSLATIONS.keys + AZ_TRANSLATIONS.keys + KA_TRANSLATIONS.keys + TEACHING_TRANSLATIONS.keys
        "Azərbaycan dili" -> EN_TRANSLATIONS.keys + AZ_TRANSLATIONS.keys + KA_TRANSLATIONS.keys + TEACHING_TRANSLATIONS.keys
        "ქართული" -> EN_TRANSLATIONS.keys + AZ_TRANSLATIONS.keys + KA_TRANSLATIONS.keys + TEACHING_TRANSLATIONS.keys
        else -> return emptySet()
    }
    return entries.filterTo(sortedSetOf()) { key ->
        when (language) {
            "English" -> EN_TRANSLATIONS[key] == null && TEACHING_TRANSLATIONS[key]?.getOrNull(0) == null
            "Azərbaycan dili" -> AZ_TRANSLATIONS[key] == null && TEACHING_TRANSLATIONS[key]?.getOrNull(1) == null
            else -> KA_TRANSLATIONS[key] == null && TEACHING_TRANSLATIONS[key]?.getOrNull(2) == null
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
        assertTrue(
            "Missing English translations: ${localizationMissingCatalogueEntries("English")}",
            localizationMissingCatalogueEntries("English").isEmpty()
        )
    }

    @Test
    fun everyRegisteredPhraseHasAzerbaijaniTranslationOrTeachingFallback() {
        assertTrue(
            "Missing Azerbaijani translations: ${localizationMissingCatalogueEntries("Azərbaycan dili")}",
            localizationMissingCatalogueEntries("Azərbaycan dili").isEmpty()
        )
    }

    @Test
    fun everyRegisteredPhraseHasGeorgianTranslationOrTeachingFallback() {
        assertTrue(
            "Missing Georgian translations: ${localizationMissingCatalogueEntries("ქართული")}",
            localizationMissingCatalogueEntries("ქართული").isEmpty()
        )
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 366' not in build or 'versionName = "1.1.256"' not in build:
    raise SystemExit("Expected source version 1.1.256/366")
BUILD.write_text(build.replace("versionCode = 366", "versionCode = 367", 1).replace(
    'versionName = "1.1.256"', 'versionName = "1.1.257"', 1
))
print("Added translation catalogue completeness helper and three language tests; version 1.1.257/367.")
