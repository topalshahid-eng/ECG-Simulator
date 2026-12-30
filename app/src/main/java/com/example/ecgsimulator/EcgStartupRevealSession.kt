package com.example.ecgsimulator

/**
 * Drives startup reveal and normal paper sweep from the same simulation clock.
 * The paper never waits for a pre-drawn viewport: it starts moving immediately,
 * while prepared beat profiles become visible at the moving right-to-left front.
 */
internal class EcgStartupRevealSession(expectedLeads: Set<String>) {
    private val leads = expectedLeads.toSet()
    private val readyByBeat = HashMap<Int, MutableSet<String>>()
    private val completedLeads = HashSet<String>()

    @Volatile private var firstBeat: Int? = null
    @Volatile private var readyThrough: Int = Int.MIN_VALUE
    @Volatile private var revealStartNanos: Long = 0L
    @Volatile private var complete: Boolean = false

    init { require(leads.isNotEmpty()) }

    @Synchronized
    fun begin(firstPreparedBeat: Int, firstVisibleBeat: Int = firstPreparedBeat, nowNanos: Long = System.nanoTime()) {
        if (firstBeat == null) {
            firstBeat = firstPreparedBeat
            readyThrough = firstPreparedBeat - 1
            // Start the sweep on the first frame, not after waveform prewarming.
            revealStartNanos = nowNanos.coerceAtLeast(1L)
        }
    }

    // Kept for call-site compatibility. Startup no longer freezes paper motion.
    fun holdScrollOffset(offset: Double) = Unit

    // Use the live simulation offset during reveal and after hand-off.
    fun effectiveScrollOffset(liveOffset: Double): Double =
        if (liveOffset.isFinite()) liveOffset else 0.0

    @Synchronized
    fun profileReady(lead: String, beatNo: Int, nowNanos: Long = System.nanoTime()) {
        if (lead !in leads || complete) return
        readyByBeat.getOrPut(beatNo) { HashSet() }.add(lead)
        advanceReadyFrontier()
    }

    private fun advanceReadyFrontier() {
        val start = firstBeat ?: return
        var next = readyThrough + 1
        while (readyByBeat[next]?.containsAll(leads) == true) {
            readyThrough = next
            next++
        }
    }

    fun isBeatReady(beatNo: Int): Boolean {
        if (complete) return true
        val start = firstBeat ?: return false
        return beatNo >= start && beatNo <= readyThrough
    }

    fun revealFrontPx(widthPx: Float, sweepSpeedPxPerSecond: Float, nowNanos: Long = System.nanoTime()): Float {
        if (complete) return 0f
        val started = revealStartNanos
        if (started == 0L || !sweepSpeedPxPerSecond.isFinite() || sweepSpeedPxPerSecond <= 0f) return widthPx
        val elapsedSeconds = ((nowNanos - started).coerceAtLeast(0L)).toDouble() / 1_000_000_000.0
        return (widthPx - elapsedSeconds * sweepSpeedPxPerSecond.toDouble()).toFloat().coerceIn(0f, widthPx)
    }

    @Synchronized
    fun markLeadViewportReady(lead: String, liveScrollOffset: Double = 0.0) {
        if (lead !in leads || complete) return
        completedLeads.add(lead)
        if (completedLeads.containsAll(leads)) complete = true
    }

    fun isComplete(): Boolean = complete

    @Synchronized
    internal fun readyThroughForTest(): Int = readyThrough
}
