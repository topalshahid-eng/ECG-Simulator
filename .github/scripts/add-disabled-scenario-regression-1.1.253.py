from pathlib import Path

ROOT = Path("source-project")
BUILD = ROOT / "app/build.gradle.kts"
TEST = ROOT / "app/src/test/java/com/example/ecgsimulator/UnsupportedScenarioCatalogTest.kt"

build = BUILD.read_text()
if 'versionName = "1.1.252"' not in build or "versionCode = 362" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.252/362")
BUILD.write_text(build.replace("versionCode = 362", "versionCode = 363").replace(
    'versionName = "1.1.252"', 'versionName = "1.1.253"'
))

if TEST.exists():
    raise SystemExit("Regression test already exists")
TEST.write_text('''package com.example.ecgsimulator

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Prevents unsupported teaching scenarios from becoming selectable without waveform validation. */
class UnsupportedScenarioCatalogTest {
    @Test
    fun everyPendingScenarioRemainsVisibleButDisabled() {
        val pending = listOf(
            EcgScenarioGroupId.RHYTHM to listOf("СА-блокада I"),
            EcgScenarioGroupId.CONDUCTION to listOf(
                "БЛНПГ + БПНПГ (бифасцикулярная)", "WPW + AV-блокада I",
                "WPW + БЛНПГ", "WPW + БПНПГ", "Синдром Lown–Ganong–Levine (LGL)",
                "Феномен сверхнормальной проводимости"
            ),
            EcgScenarioGroupId.ELECTROLYTE to listOf(
                "Отравление блокаторами кальциевых каналов", "Отравление бета-блокаторами",
                "Отравление антиаритмиками (IC класс)", "Гипертиреоз (ЭКГ-признаки)",
                "Гипотиреоз (ЭКГ-признаки)", "Феохромоцитома (ЭКГ-признаки)",
                "Болезнь Аддисона (ЭКГ-признаки)", "Гиперальдостеронизм (ЭКГ-признаки)"
            ),
            EcgScenarioGroupId.PACING to listOf(
                "Стимуляция с Twiddler syndrome", "Применение магнита (magnet application)",
                "Переключение режима (mode switch)", "Частотная адаптация (rate response)",
                "Гистерезис (hysteresis)", "Ночной режим (sleep rate)", "Оптимизация AV-задержки",
                "Удлинение PVARP", "Удлинение VRP", "Скрытая волна трепетания (blanked flutter wave)",
                "Oversensing дальнего R-зубца", "Oversensing T-волны", "Oversensing миопотенциалов",
                "Дислокация электрода", "Перфорация", "Инфекция", "Тромбоз", "Трикуспидальная регургитация"
            )
        )

        assertTrue("Expected exactly 33 pending scenarios", pending.sumOf { it.second.size } == 33)
        pending.forEach { (group, labels) ->
            val catalog = scenarioGroupById.getValue(group).options
            labels.forEach { label ->
                val option = EcgScenarioOptionId.fromLegacy(group, label)
                assertTrue("Pending scenario must remain visible: $label", catalog.contains(label))
                assertTrue("Pending scenario must resolve in typed catalog: $label", option != null)
                assertFalse("Pending scenario must remain unsupported: $label", scenarioOptionHasWaveformSupport(option))
                assertFalse("Pending scenario must remain unselectable: $label", scenarioOptionIsEnabled(option!!, emptyMap()))
            }
        }
    }
}
''')
print("Added 33-scenario regression guard; version 1.1.253 (363).")
