from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
main = root / "app/src/main/java/com/example/ecgsimulator"
models = main / "EcgLeadDisplayModels.kt"
canvas = main / "EcgCanvas.kt"
test = root / "app/src/test/java/com/example/ecgsimulator/EcgLeadGridLayoutTest.kt"

model_text = models.read_text()
helper = """

// Arrange a 12-lead set as four vertical columns of three leads each.
// The source list remains column-major (top-to-bottom, left-to-right), while
// Compose rows are transposed for display. Other panel counts retain row-major
// chunking so compact and accessibility layouts remain adaptive.
internal fun leadGridRows(leads: List<String>, columns: Int): List<List<String>> {
    val safeColumns = columns.coerceAtLeast(1)
    if (leads.size == 12 && safeColumns == 4) {
        val verticalColumns = leads.chunked(3)
        return (0 until 3).map { row ->
            verticalColumns.mapNotNull { it.getOrNull(row) }
        }
    }
    return leads.chunked(safeColumns)
}
"""
if "internal fun leadGridRows(" not in model_text:
    models.write_text(model_text.rstrip() + helper)

canvas_text = canvas.read_text()
old = "            leads.chunked(columns).forEach { rowLeads ->"
new = "            leadGridRows(leads, columns).forEach { rowLeads ->"
if new not in canvas_text:
    if old not in canvas_text:
        raise SystemExit("LeadGrid row chunking anchor not found")
    canvas.write_text(canvas_text.replace(old, new, 1))

if not test.exists():
    test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Test

class EcgLeadGridLayoutTest {
    private fun readDownColumns(rows: List<List<String>>): List<String> =
        (0 until (rows.maxOfOrNull { it.size } ?: 0)).flatMap { column ->
            rows.mapNotNull { it.getOrNull(column) }
        }

    @Test
    fun standardLeadsRenderAsFourVerticalColumnsOfThree() {
        val leads = leadsForDisplayMode("standard")
        assertEquals(
            listOf(
                listOf("I", "aVR", "V1", "V4"),
                listOf("II", "aVL", "V2", "V5"),
                listOf("III", "aVF", "V3", "V6")
            ),
            leadGridRows(leads, 4)
        )
        assertEquals(leads, readDownColumns(leadGridRows(leads, 4)))
    }

    @Test
    fun rightSidedLeadsRenderAsFourVerticalColumnsOfThree() {
        val leads = leadsForDisplayMode("right")
        assertEquals(
            listOf(
                listOf("I", "aVR", "V1", "V4R"),
                listOf("II", "aVL", "V2", "V5R"),
                listOf("III", "aVF", "V3R", "V6R")
            ),
            leadGridRows(leads, 4)
        )
        assertEquals(leads, readDownColumns(leadGridRows(leads, 4)))
    }

    @Test
    fun dorsalLeadsRenderAsFourVerticalColumnsOfThree() {
        val leads = leadsForDisplayMode("dorsal")
        assertEquals(
            listOf(
                listOf("II", "V1", "V6", "V9"),
                listOf("III", "V2", "V7", "V3R"),
                listOf("aVF", "V3", "V8", "V4R")
            ),
            leadGridRows(leads, 4)
        )
        assertEquals(leads, readDownColumns(leadGridRows(leads, 4)))
    }

    @Test
    fun nonFourColumnLayoutsKeepExistingRowMajorBehavior() {
        assertEquals(
            listOf(listOf("I", "II", "III"), listOf("aVR", "aVL", "aVF")),
            leadGridRows(listOf("I", "II", "III", "aVR", "aVL", "aVF"), 3)
        )
    }
}
""")
