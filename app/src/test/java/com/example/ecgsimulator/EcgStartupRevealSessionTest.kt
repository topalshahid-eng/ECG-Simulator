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
    fun revealFrontStartsAtRightAndMovesLeftAtPaperSweepSpeed() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(0)
        for (beat in 0 until 8) {
            session.profileReady("I", beat, 2_000_000_000L)
            session.profileReady("II", beat, 2_000_000_000L)
        }
        assertEquals(500f, session.revealFrontPx(500f, 200f, 2_000_000_000L), 0.001f)
        assertEquals(400f, session.revealFrontPx(500f, 200f, 2_500_000_000L), 0.001f)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 4_500_000_000L), 0.001f)
    }

    @Test
    fun sessionCompletesOnlyAfterEveryLeadHasReachedTheLeftEdge() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(4)
        for (beat in 4 until 12) {
            session.profileReady("I", beat, 3_000_000_000L)
            session.profileReady("II", beat, 3_000_000_000L)
        }
        session.holdScrollOffset(120.0)
        session.markLeadViewportReady("I", 200.0)
        assertFalse(session.isComplete())
        session.markLeadViewportReady("II", 200.0)
        assertTrue(session.isComplete())
        assertEquals(120.0, session.effectiveScrollOffset(200.0), 0.001)
        assertEquals(150.0, session.effectiveScrollOffset(230.0), 0.001)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 3_000_000_000L), 0.001f)
    }

    @Test
    fun scrollOffsetStaysFixedDuringRevealAndResumesWithoutAJump() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(10)
        session.holdScrollOffset(75.0)
        assertEquals(75.0, session.effectiveScrollOffset(175.0), 0.001)
        session.markLeadViewportReady("I", 225.0)
        assertEquals(75.0, session.effectiveScrollOffset(225.0), 0.001)
        session.markLeadViewportReady("II", 225.0)
        assertEquals(75.0, session.effectiveScrollOffset(225.0), 0.001)
        assertEquals(90.0, session.effectiveScrollOffset(240.0), 0.001)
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
