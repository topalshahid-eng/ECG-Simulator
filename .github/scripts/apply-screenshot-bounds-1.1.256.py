from pathlib import Path

ROOT = Path("source-project")
BASE = ROOT / "app/src/main/java/com/example/ecgsimulator"
TESTS = ROOT / "app/src/test/java/com/example/ecgsimulator"
BUILD = ROOT / "app/build.gradle.kts"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text()
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match, found {count}")
    path.write_text(source.replace(old, new, 1))


bounds_file = BASE / "EcgScreenshotBounds.kt"
if bounds_file.exists():
    raise SystemExit("EcgScreenshotBounds.kt already exists; refusing duplicate insertion")
bounds_file.write_text("""package com.example.ecgsimulator

internal data class EcgScreenshotBounds(
    val top: Int,
    val bottom: Int
)

internal fun resolveEcgScreenshotBounds(
    screenshotTop: Int,
    screenshotBottom: Int,
    viewHeight: Int
): EcgScreenshotBounds? {
    if (viewHeight <= 0 || screenshotTop < 0 || screenshotBottom <= screenshotTop) {
        return null
    }

    val top = screenshotTop.coerceIn(0, viewHeight)
    val bottom = screenshotBottom.coerceIn(0, viewHeight)
    return if (bottom > top) EcgScreenshotBounds(top, bottom) else null
}
""")

exporter = BASE / "EcgImageExporter.kt"
replace_once(
    exporter,
    """        val width = composeView.width
        val height = composeView.height
        val top = screenshotTop.coerceIn(0, height)
        val bottom = screenshotBottom.coerceIn(0, height)
        if (width > 0 && bottom > top) {
""",
    """        val width = composeView.width
        val height = composeView.height
        val bounds = resolveEcgScreenshotBounds(screenshotTop, screenshotBottom, height)
        if (width > 0 && bounds != null) {
""",
    "export bounds validation",
)
replace_once(
    exporter,
    "                val cropped = Bitmap.createBitmap(full, 0, top, width, bottom - top)\n",
    "                val cropped = Bitmap.createBitmap(full, 0, bounds.top, width, bounds.bottom - bounds.top)\n",
    "crop rectangle",
)

test_file = TESTS / "EcgScreenshotBoundsTest.kt"
if test_file.exists():
    raise SystemExit("EcgScreenshotBoundsTest.kt already exists; refusing duplicate insertion")
test_file.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertNotNull
import org.junit.Test

class EcgScreenshotBoundsTest {
    @Test
    fun validMeasuredBoundsArePreserved() {
        assertEquals(EcgScreenshotBounds(120, 840), resolveEcgScreenshotBounds(120, 840, 1000))
    }

    @Test
    fun missingTopSentinelRejectsExportBounds() {
        assertNull(resolveEcgScreenshotBounds(-1, 840, 1000))
    }

    @Test
    fun missingBottomSentinelRejectsExportBounds() {
        assertNull(resolveEcgScreenshotBounds(120, -1, 1000))
    }

    @Test
    fun reversedOrEmptyBoundsAreRejected() {
        assertNull(resolveEcgScreenshotBounds(840, 120, 1000))
        assertNull(resolveEcgScreenshotBounds(120, 120, 1000))
    }

    @Test
    fun bottomIsClampedToViewHeight() {
        assertEquals(EcgScreenshotBounds(120, 1000), resolveEcgScreenshotBounds(120, 1200, 1000))
    }

    @Test
    fun zeroHeightAndBoundsOutsideViewAreRejected() {
        assertNull(resolveEcgScreenshotBounds(0, 1, 0))
        assertNull(resolveEcgScreenshotBounds(1200, 1300, 1000))
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 365' not in build or 'versionName = "1.1.255"' not in build:
    raise SystemExit("Unexpected base version; expected 1.1.255/365")
build = build.replace("versionCode = 365", "versionCode = 366", 1)
build = build.replace('versionName = "1.1.255"', 'versionName = "1.1.256"', 1)
BUILD.write_text(build)

source = exporter.read_text()
if "screenshotTop.coerceIn" in source or "screenshotBottom.coerceIn" in source:
    raise SystemExit("Unchecked screenshot coordinate clamping remains in exporter")
if "resolveEcgScreenshotBounds" not in source:
    raise SystemExit("Exporter does not use validated screenshot bounds")

print("Added validated screenshot bounds and six regression tests; bumped to 1.1.256/versionCode 366.")
