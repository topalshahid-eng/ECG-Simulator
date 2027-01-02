from pathlib import Path

ROOT = Path("source-project")
BASE = ROOT / "app/src/main/java/com/example/ecgsimulator"
TESTS = ROOT / "app/src/test/java/com/example/ecgsimulator"
BUILD = ROOT / "app/build.gradle.kts"

localization = BASE / "EcgScenarioLocalization.kt"
source = localization.read_text()
anchor = '''    "БПНПГ + AV-блокада I" to listOf("RBBB + first-degree AV block", "Sağ budaq blokadası + I dərəcəli AV blokada", "მარჯვენა ფეხის ბლოკადა + I ხარისხის AV ბლოკადა")
)'''
entries = '''    "БПНПГ + AV-блокада I" to listOf("RBBB + first-degree AV block", "Sağ budaq blokadası + I dərəcəli AV blokada", "მარჯვენა ფეხის ბლოკადა + I ხარისხის AV ბლოკადა"),
    "Атриовентрикулярная диссоциация" to listOf("Atrioventricular dissociation", "Atrioventrikulyar dissosiasiya", "ატრიოვენტრიკულური დისოციაცია"),
    "Блокада выхода из синусового узла (SA exit block)" to listOf("Sinoatrial exit block", "Sinoatrial çıxış blokadası", "სინოატრიული გამოსავლის ბლოკადა"),
    "Желудочковая квадригеминия" to listOf("Ventricular quadrigeminy", "Mədəcik kvadrigeminiyası", "პარკუჭოვანი კვადრიგემინია"),
    "Желудочковый эктопический ритм" to listOf("Ventricular ectopic rhythm", "Mədəcik ektopik ritmi", "პარკუჭოვანი ექტოპიური რიტმი"),
    "Идиовентрикулярный ритм (медленный)" to listOf("Slow idioventricular rhythm", "Yavaş idioventrikulyar ritm", "ნელი იდიოვენტრიკულური რიტმი"),
    "Конкуренция ритмов (парасистолия)" to listOf("Competing rhythms (parasystole)", "Ritmlərin rəqabəti (parasistoliya)", "რიტმების კონკურენცია (პარასისტოლია)"),
    "Миграция водителя ритма с паузами" to listOf("Wandering pacemaker with pauses", "Fasilələrlə ritm sürücüsünün miqrasiyası", "რიტმის წამყვანის მიგრაცია პაუზებით"),
    "Парасистолия желудочковая" to listOf("Ventricular parasystole", "Mədəcik parasistoliyası", "პარკუჭოვანი პარასისტოლია"),
    "Парасистолия предсердная" to listOf("Atrial parasystole", "Qulaqcıq parasistoliyası", "წინაგულოვანი პარასისტოლია"),
    "Предсердная бигеминия" to listOf("Atrial bigeminy", "Qulaqcıq bigeminiyası", "წინაგულოვანი ბიგემინია"),
    "Предсердная тригеминия" to listOf("Atrial trigeminy", "Qulaqcıq trigeminiyası", "წინაგულოვანი ტრიგემინია"),
    "Предсердный эктопический ритм" to listOf("Atrial ectopic rhythm", "Qulaqcıq ektopik ritmi", "წინაგულოვანი ექტოპიური რიტმი"),
    "СА-блокада I" to listOf("Sinoatrial block I", "Sinoatrial blokada I", "სინოატრიული ბლოკადა I"),
    "СА-блокада II" to listOf("Sinoatrial block II", "Sinoatrial blokada II", "სინოატრიული ბლოკადა II"),
    "СА-блокада III" to listOf("Sinoatrial block III", "Sinoatrial blokada III", "სინოატრიული ბლოკადა III"),
    "Синдром слабости синусового узла (бради-форма)" to listOf("Sick sinus syndrome (bradycardic form)", "Sinus düyününün zəifliyi sindromu (bradikardik forma)", "სინუსური კვანძის სისუსტის სინდრომი (ბრადიკარდიული ფორმა)"),
    "Синдром слабости синусового узла (тахи-форма)" to listOf("Sick sinus syndrome (tachycardic form)", "Sinus düyününün zəifliyi sindromu (taxikardik forma)", "სინუსური კვანძის სისუსტის სინდრომი (ტაქიკარდიული ფორმა)"),
    "Синусовая аритмия (дыхательная)" to listOf("Respiratory sinus arrhythmia", "Tənəffüs sinus aritmiyası", "რესპირატორული სინუსური არითმია"),
    "Синусовая пауза / остановка синусового узла" to listOf("Sinus pause / sinus arrest", "Sinus pauzası / sinus düyününün dayanması", "სინუსური პაუზა / სინუსური კვანძის გაჩერება"),
    "Трепетание предсердий 4:1" to listOf("Atrial flutter 4:1", "Qulaqcıq flateri 4:1", "წინაგულების თრთოლვა 4:1"),
    "Тройные желудочковые экстрасистолы" to listOf("Ventricular triplets", "Mədəcik ekstrasistollarının üçlüyü", "პარკუჭოვანი ექსტრასისტოლების სამეული"),
    "Ускоренный узловой ритм" to listOf("Accelerated junctional rhythm", "Sürətlənmiş AV düyün ritmi", "აჩქარებული კვანძოვანი რიტმი")
)'''
if source.count(anchor) != 1:
    raise SystemExit("Expected scenario translation insertion point not found exactly once")
localization.write_text(source.replace(anchor, entries, 1))

test = TESTS / "EcgRhythmLocalizationCoverageTest.kt"
if test.exists():
    raise SystemExit("Rhythm localization coverage test already exists")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test

class EcgRhythmLocalizationCoverageTest {
    @Test
    fun everyRhythmScenarioHasEnglishAzerbaijaniAndGeorgianLabels() {
        val languages = listOf("English", "Azərbaycan dili", "ქართული")
        val options = scenarioGroupById.getValue(EcgScenarioGroupId.RHYTHM).options
            .map { it.removeSuffix("*") }
            .distinct()
        val missing = options.flatMap { option ->
            languages.filter { language -> scenarioText(option, language) == option }
                .map { language -> "$language: $option" }
        }
        assertTrue("Missing rhythm translations: ${missing.joinToString()}", missing.isEmpty())
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 366' not in build or 'versionName = "1.1.256"' not in build:
    raise SystemExit("Unexpected base version; expected 1.1.256/366")
build = build.replace("versionCode = 366", "versionCode = 367", 1)
build = build.replace('versionName = "1.1.256"', 'versionName = "1.1.257"', 1)
BUILD.write_text(build)

print("Added 22 rhythm translations and a three-language coverage test; bumped to 1.1.257/versionCode 367.")
