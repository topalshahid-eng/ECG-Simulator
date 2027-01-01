from pathlib import Path

ROOT = Path("source-project")
PACKAGE = "com/example/ecgsimulator"


def split_test_class(source_name, groups):
    source = ROOT / "app/src/test/java" / PACKAGE / source_name
    lines = source.read_text().splitlines()
    class_index = next(i for i, line in enumerate(lines) if line.startswith("class "))
    header = lines[:class_index]
    starts = [i for i, line in enumerate(lines) if line == "    @Test"]
    class_members = lines[class_index + 1:starts[0]]
    body_end = len(lines) - 1
    methods = {}
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else body_end
        declaration = next((lines[i] for i in range(start + 1, end) if lines[i].startswith("    fun ")), None)
        if declaration is None:
            raise RuntimeError(f"Missing test function after line {start + 1} in {source}")
        name = declaration.split("fun ", 1)[1].split("(", 1)[0]
        methods[name] = lines[start:end]

    assigned = [name for _, names in groups for name in names]
    if len(assigned) != len(set(assigned)) or set(assigned) != set(methods):
        missing = sorted(set(methods) - set(assigned))
        unknown = sorted(set(assigned) - set(methods))
        raise RuntimeError(f"Test split mismatch in {source}: missing={missing}, unknown={unknown}")

    for class_name, names in groups:
        output = header + [f"class {class_name} {{"]
        output.extend(class_members)
        for name in names:
            output.extend(methods[name])
            output.append("")
        output.append("}")
        target = source.with_name(class_name + ".kt")
        target.write_text("\n".join(output) + "\n")
        if len(output) > 500:
            raise RuntimeError(f"Refactored test still exceeds 500 lines: {target} ({len(output)})")
    source.unlink()


split_test_class("EcgWaveformCacheTest.kt", [
    ("EcgWaveformCachePrewarmTest", [
        "prewarmBuildsRequestedVisibleBeatsOnBackgroundWorkers",
        "prewarmStagesFutureBeatsUntilTheCurrentBeatIsReady",
        "prewarmDoesNotRebuildProfilesAlreadyInCache",
        "prewarmExtendsForNewViewportGenerationAndReportsCachedProfiles",
        "frameSamplerKeepsOneFallbackProfileForTheWholeFrameAndRefreshesNextFrame",
        "lookupMatchesOriginalWaveformAtGridSamples",
        "lookupInterpolatesWithSmallErrorBetweenGridSamples",
        "beatSpecificMorphologyIsNotReusedAcrossBeats",
        "frameSamplerMatchesOriginalAcrossBeatTransitions",
        "frameSamplerRechecksMissingProfileAtNextFrame",
        "cacheRemainsBounded",
    ]),
    ("EcgWaveformCacheConcurrencyTest", [
        "cacheMissReturnsWithoutSynthesisAndWarmsOffThread",
        "failedBackgroundProfileClearsPendingMarkerAndCanBeRetried",
        "atrialFibrillationCacheDoesNotApplyRrScalingTwice",
        "successfulBackgroundProfileNotifiesObserverExactlyOnce",
        "throwingProfileBuiltObserverDoesNotReportSuccessfulBuildAsFailure",
        "profileExecutorRejectsExcessWorkWithoutRunningItOnCallerThread",
        "sharedProfileExecutorUsesFiniteQueueConfiguration",
        "simultaneousCacheMissesScheduleOnlyOneProfileBuildPerBeat",
    ]),
    ("EcgWaveformCacheIdentityLifecycleTest", [
        "displayOnlyGainAndSpeedChangesKeepWaveformCacheKeyStable",
        "waveformParameterChangesRemainPartOfCacheIdentity",
        "extendingPrewarmAnnouncesAlreadyCachedProfilesInNewlyVisibleRange",
        "closingCachePreventsRunningProfileFromPublishingOrNotifying",
        "closingCacheIsIdempotentAndClearsAlreadyCachedProfiles",
    ]),
])

split_test_class("PacingModesWaveformTest.kt", [
    ("PacingModesWaveformCoreTest", [
        "everySupportedPacingModeProducesFiniteSignalAcrossAllLeads",
        "pacingArtifactsAreProducedOnlyByModesThatPaceThatChamber",
        "demandModesRespectIntrinsicSensingWhileAsynchronousModesKeepTheirOutput",
        "dualChamberRefractoryPeriodsSuppressDemandPacingButNotAsynchronousPacing",
        "pmtReentryTimingRequiresRetrogradePOutsidePvarpAndClosesTheLoop",
        "pmtScenarioBuildsDddReentryLoopAndPvarpTerminatesIt",
    ]),
    ("PacingModesFaultScenariosTest", [
        "pacemakerSyndromeUsesVviPacingWithUntrackedRetrogradeP",
        "leadFractureProducesIntermittentVentricularLossOfCapture",
        "insulationFailureProducesLeadNoiseAndIntermittentInhibition",
        "batteryDepletionUsesReducedVviOutputAndEriRate",
        "electromagneticInterferenceAddsMainsArtifactAndIntermittentlyInhibitsPacing",
        "exactPacingFaultSynonymsResolveToImplementedWaveformModes",
        "explicitCaptureScenarioUsesTheSelectedImplementedPacingMode",
        "pseudofusionAddsAnIntracomplexPacingSpikeWithoutChangingIntrinsicQrs",
        "pacingFaultScenariosRemainFiniteAtOutputAndSensitivityBoundaries",
    ]),
])

canvas = ROOT / "app/src/main/java" / PACKAGE / "EcgCanvas.kt"
source = canvas.read_text()
first_decl = source.index("internal val monitorBg")
trace_start = source.index("@Composable\ninternal fun EcgTrace(")
projection_start = source.index("internal fun ecgMillimetersToPx(")
header = source[:first_decl]
layout = source[first_decl:trace_start]
trace = source[trace_start:projection_start]
projection = source[projection_start:]
if not layout or not trace or not projection:
    raise RuntimeError("Could not safely identify EcgCanvas responsibilities")
base = canvas.parent
(base / "EcgCanvasLayout.kt").write_text(header + layout)
(base / "EcgTraceCanvas.kt").write_text(header + trace)
(base / "EcgLeadProjection.kt").write_text(
    "package com.example.ecgsimulator\n\nimport kotlin.math.PI\n\n" + projection
)
canvas.unlink()

gradle = ROOT / "app/build.gradle.kts"
build = gradle.read_text()
if build.count("versionCode = 347") != 1 or build.count('versionName = "1.1.237"') != 1:
    raise RuntimeError("Unexpected base app version; refusing unsafe version bump")
gradle.write_text(build.replace("versionCode = 347", "versionCode = 348").replace('versionName = "1.1.237"', 'versionName = "1.1.238"'))

print("Refactored oversized test files and split EcgCanvas by layout, trace rendering, and lead projection.")
