from pathlib import Path
ROOT = Path("source-project")
def edit(rel, old, new, count=1):
    p=ROOT/rel
    s=p.read_text()
    n=s.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} matches, found {n}: {old[:100]!r}")
    p.write_text(s.replace(old,new))

models="app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
edit(models,
    '"Стимуляция с захватом (capture)", "Стимуляция с псевдофузией", "Стимуляция с pacemaker-mediated tachycardia (PMT)"',
    '"Стимуляция с захватом (capture)", "Стимуляция с синтезом (fusion)", "Стимуляция с псевдофузией", "Стимуляция с pacemaker-mediated tachycardia (PMT)"')
edit(models,
    'settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> "VVI"',
    'settings.scenarioPacing == "Стимуляция с синтезом (fusion)" || settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> "VVI"')

timing="app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing,
    'val pseudofusion = independent && settings.scenarioPacing == "Стимуляция с псевдофузией"\n    val ventricularPaced',
    'val pseudofusion = independent && settings.scenarioPacing == "Стимуляция с псевдофузией"\n    val fusion = independent && settings.scenarioPacing == "Стимуляция с синтезом (fusion)"\n    val ventricularPaced')
edit(timing,
    '        dualPaced -> pacingQrsCenter(mode, true, settings.pacingAvDelay, rr)\n        ventricularPaced -> 0.53f',
    '        dualPaced -> pacingQrsCenter(mode, true, settings.pacingAvDelay, rr)\n        fusion -> 0.50f\n        ventricularPaced -> 0.53f')

adapters="app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters,
    '"Стимуляция с захватом (capture)", "Стимуляция без захвата (non-capture)", "Стимуляция с псевдофузией"',
    '"Стимуляция с захватом (capture)", "Стимуляция без захвата (non-capture)", "Стимуляция с синтезом (fusion)", "Стимуляция с псевдофузией"')

wave="app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave,
    'val pacingPseudofusion = independentPacing && s.scenarioPacing == "Стимуляция с псевдофузией"\n    val pacingPmt',
    'val pacingPseudofusion = independentPacing && s.scenarioPacing == "Стимуляция с псевдофузией"\n    // Fusion combines intrinsic activation with a coincident ventricular pacing impulse.\n    val pacingFusion = independentPacing && s.scenarioPacing == "Стимуляция с синтезом (fusion)"\n    val pacingFusionBeat = pacingFusion && Math.floorMod(beatNo, 3) == 1\n    val pacingPmt')
edit(wave,
    'val ventricularIntrinsicSensed = s.ventricularSensitivity <= 2.5f && !pacingFault && !pacingPmt && !pacingInsulationFailure',
    'val ventricularIntrinsicSensed = s.ventricularSensitivity <= 2.5f && !pacingFault && !pacingPmt && !pacingInsulationFailure && !pacingFusionBeat')
edit(wave,
    '(!(ventricularDemandOutput && ventricularIntrinsicSensed) || pacingPseudofusion) && pacingPulsePresent',
    '(!(ventricularDemandOutput && ventricularIntrinsicSensed) || pacingPseudofusion || pacingFusionBeat) && pacingPulsePresent')
edit(wave,
    'ventricularPacingAllowed && !(ventricularDemandOutput && ventricularIntrinsicSensed) && !insulationNoiseInhibits)',
    'ventricularPacingAllowed && (!(ventricularDemandOutput && ventricularIntrinsicSensed) || pacingFusionBeat) && !insulationNoiseInhibits)')
edit(wave,
    '    } else 0f\n    val t = tWave * blockEffect',
    '    } else 0f\n    // A fused complex is a weighted superposition, not a full paced QRS.\n    val blendedPacedQrsMorphology = pacedQrsMorphology * (if (pacingFusionBeat) 0.42f else 1f)\n    val t = tWave * blockEffect')
edit(wave,
    '(qrs + atrialParasystoleQrs + ventricularParasystoleQrs + pacedQrsMorphology + stShape + osbornWave)',
    '(qrs + atrialParasystoleQrs + ventricularParasystoleQrs + blendedPacedQrsMorphology + stShape + osbornWave)')

test="app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(test,
    '        val notYetModeled = listOf(\n            "Стимуляция с синтезом (fusion)",\n            "Стимуляция с Twiddler syndrome"',
    '        val notYetModeled = listOf(\n            "Стимуляция с Twiddler syndrome"')
test_body = '''    @Test
    fun fusionPacingCombinesIntrinsicAndPacedQrsIntermittently() {
        val fusion = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            pacingMode = "VVI",
            ventricularOutputAmplitude = 3.5f,
            ventricularSensitivity = 2.0f,
            scenarioPacing = "Стимуляция с синтезом (fusion)"
        ).normalized()
        val lowOutput = fusion.copy(ventricularOutputAmplitude = 0.5f)
        assertTrue(scenarioOptionHasWaveformSupport(5, "Стимуляция с синтезом (fusion)"))
        assertTrue(hasIndependentPacingSelection(fusion))
        assertTrue(isPacingScenario(fusion))
        var fusionSpikeDetected = false
        var fusionMorphologyDetected = false
        for (lead in allLeads) {
            for (beatNo in 0..5) {
                val qrsCenter = ventricularQrsPhase(fusion, beatNo) ?: 0.50f
                val spikePhase = qrsCenter - 0.018f
                for (phase in samplePhases) {
                    val actual = ecgWave(phase, fusion, lead, false, false, beatNo)
                    assertTrue("Non-finite fusion signal: lead=$lead beat=$beatNo phase=$phase", actual.isFinite())
                }
                val spikeDelta = ecgWave(spikePhase, fusion, lead, false, false, beatNo) -
                    ecgWave(spikePhase, lowOutput, lead, false, false, beatNo)
                if (beatNo % 3 == 1) {
                    fusionSpikeDetected = fusionSpikeDetected || kotlin.math.abs(spikeDelta) > VENTRICULAR_SPIKE_BASE * 0.8f
                    val offsets = listOf(-0.035f, -0.030f, -0.025f, -0.020f, -0.015f, -0.010f, -0.005f,
                        0f, 0.005f, 0.010f, 0.015f, 0.020f, 0.025f, 0.030f, 0.035f, 0.040f, 0.045f, 0.050f, 0.055f)
                    val morphologyDelta = offsets.maxOf { offset ->
                        kotlin.math.abs(ecgWave(qrsCenter + offset, fusion, lead, false, false, beatNo) -
                            ecgWave(qrsCenter + offset, lowOutput, lead, false, false, beatNo))
                    }
                    fusionMorphologyDetected = fusionMorphologyDetected || morphologyDelta > 0.025f
                } else {
                    assertEquals("Intrinsic beat should inhibit pacing in $lead", 0f, spikeDelta, 0.00002f)
                }
            }
        }
        assertTrue("Fusion pacing artifact must be visible in at least one lead", fusionSpikeDetected)
        assertTrue("Fusion paced QRS contribution must be measurable in at least one lead", fusionMorphologyDetected)
    }

'''
edit(test,
    '    @Test\n    fun pseudofusionAddsAnIntracomplexPacingSpikeWithoutChangingIntrinsicQrs()',
    test_body + '    @Test\n    fun pseudofusionAddsAnIntracomplexPacingSpikeWithoutChangingIntrinsicQrs()')

gradle="app/build.gradle.kts"
edit(gradle, "versionCode = 341", "versionCode = 342")
edit(gradle, 'versionName = "1.1.231"', 'versionName = "1.1.232"')
print("Applied fusion pacing model for 1.1.232")
