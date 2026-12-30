package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgStartupRevealSessionTest {
    @Test
    fun beatIsNotReleasedUntilEveryLeadHasItsExactProfile() {
        val session = EcgStartupRevealSession(setOf("I", "II", "V1"))
        session.begin(10, nowNanos = 1_000_000_000L)
        session.profileReady("I", 10)
        session.profileReady("II", 10)
        assertFalse(session.isBeatReady(10))
        session.profileReady("V1", 10)
        assertTrue(session.isBeatReady(10))
        assertEquals(10, session.readyThroughForTest())
    }

    @Test
    fun revealAndPaperMotionStartImmediatelyWithoutWaitingForProfiles() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(0, nowNanos = 2_000_000_000L)
        assertEquals(500f, session.revealFrontPx(500f, 200f, 2_000_000_000L), 0.001f)
        assertEquals(400f, session.revealFrontPx(500f, 200f, 2_500_000_000L), 0.001f)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 4_500_000_000L), 0.001f)
        assertFalse(session.isBeatReady(0))
    }

    @Test
    fun paperOffsetMovesDuringRevealAndRemainsContinuousAfterCompletion() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(4, nowNanos = 3_000_000_000L)
        assertEquals(120.0, session.effectiveScrollOffset(120.0), 0.001)
        assertEquals(200.0, session.effectiveScrollOffset(200.0), 0.001)
        session.markLeadViewportReady("I", 200.0)
        assertFalse(session.isComplete())
        session.markLeadViewportReady("II", 200.0)
        assertTrue(session.isComplete())
        assertEquals(230.0, session.effectiveScrollOffset(230.0), 0.001)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 3_000_000_000L), 0.001f)
    }

    @Test
    fun laterBeatCannotSkipAnUnpreparedBeat() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(20, nowNanos = 4_000_000_000L)
        listOf("I", "II").forEach { session.profileReady(it, 21) }
        assertFalse(session.isBeatReady(21))
        listOf("I", "II").forEach { session.profileReady(it, 20) }
        assertTrue(session.isBeatReady(20))
        assertTrue(session.isBeatReady(21))
        assertEquals(21, session.readyThroughForTest())
    }
}
