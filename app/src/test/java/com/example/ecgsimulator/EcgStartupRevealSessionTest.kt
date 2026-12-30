package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgStartupRevealSessionTest {
    @Test
    fun beatIsNotReleasedUntilEveryLeadHasItsExactProfile() {
        val session = EcgStartupRevealSession(setOf("I", "II", "V1"))
        session.begin(10)
        session.profileReady("I", 10, 1_000_000_000L)
        session.profileReady("II", 10, 1_010_000_000L)
        assertFalse(session.isBeatReady(10))
        session.profileReady("V1", 10, 1_020_000_000L)
        assertTrue(session.isBeatReady(10))
        assertEquals(10, session.readyThroughForTest())
    }

    @Test
    fun revealFrontMovesAtPaperSweepSpeedAndIsSharedByAllLeads() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(0)
        session.profileReady("I", 0, 2_000_000_000L)
        session.profileReady("II", 0, 2_000_000_000L)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 2_000_000_000L), 0.001f)
        assertEquals(100f, session.revealFrontPx(500f, 200f, 2_500_000_000L), 0.001f)
    }

    @Test
    fun sessionCompletesOnlyAfterEveryLeadHasReachedTheReadyRightEdge() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(4)
        session.profileReady("I", 4, 3_000_000_000L)
        session.profileReady("II", 4, 3_000_000_000L)
        session.markLeadViewportReady("I")
        assertFalse(session.isComplete())
        session.markLeadViewportReady("II")
        assertTrue(session.isComplete())
        assertEquals(500f, session.revealFrontPx(500f, 200f, 3_000_000_000L), 0.001f)
    }

    @Test
    fun laterBeatCannotSkipAnUnpreparedBeat() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(20)
        listOf("I", "II").forEach { session.profileReady(it, 21, 4_000_000_000L) }
        assertFalse(session.isBeatReady(21))
        listOf("I", "II").forEach { session.profileReady(it, 20, 4_100_000_000L) }
        assertTrue(session.isBeatReady(20))
        assertTrue(session.isBeatReady(21))
        assertEquals(21, session.readyThroughForTest())
    }
}
