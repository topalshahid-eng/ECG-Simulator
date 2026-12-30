package com.example.ecgsimulator

/**
 * Coordinates the cold-start sweep across every visible lead.
 * A beat becomes drawable only after its exact waveform profile is ready
 * for every lead in this display group. The reveal front moves from the
 * right edge toward the left at the physical speed of the ECG paper sweep.
 */
internal class EcgStartupRevealSession(expectedLeads: Set<String>) {
    private val leads = expectedLeads.toSet()
    private val readyByBeat = HashMap<Int, MutableSet<String>>()
    private val completedLeads = HashSet<String>()

    @Volatile private var firstBeat: Int? = null
    @Volatile private var revealStartBeat: Int? = null
    @Volatile private var readyThrough: Int = Int.MIN_VALUE
    @Volatile private var revealStartNanos: Long = 0L
    @Volatile private var heldScrollOffset: Double? = null
    @Volatile private var completedAtScrollOffset: Double? = null
    @Volatile private var complete: Boolean = false

    init {
        require(leads.isNotEmpty())
    }

    @Synchronized
    fun begin(firstPreparedBeat: Int, firstVisibleBeat: Int = firstPreparedBeat) {
        if (firstBeat == null) {
            firstBeat = firstPreparedBeat
            revealStartBeat = firstVisibleBeat
            readyThrough = firstPreparedBeat - 1
            advanceReadyFrontier()
        }
    }

    fun holdScrollOffset(offset: Double) {
        if (!offset.isFinite()) return
        synchronized(this) {
            if (heldScrollOffset == null && !complete) heldScrollOffset = offset
        }
    }

    /**
     * Keep the waveform time origin fixed during the initial reveal. At hand-off,
     * subtract the exact accumulated scroll so normal motion resumes without a jump.
     */
    fun effectiveScrollOffset(liveOffset: Double): Double {
        if (!liveOffset.isFinite()) return 0.0
        val held = heldScrollOffset ?: return liveOffset
        val completedAt = completedAtScrollOffset
        return if (complete && completedAt != null) liveOffset - (completedAt - held) else held
    }

    @Synchronized
    fun profileReady(lead: String, beatNo: Int, nowNanos: Long = System.nanoTime()) {
        if (lead !in leads || complete) return
        readyByBeat.getOrPut(beatNo) { HashSet() }.add(lead)
        if (revealStartNanos == 0L && initialViewportReady()) {
            revealStartNanos = nowNanos.coerceAtLeast(1L)
        }
        advanceReadyFrontier()
    }

    // Wait until the initial viewport and a safety margin are fully prepared.
    private fun initialViewportReady(): Boolean {
        val visibleStart = revealStartBeat ?: return false
        return (visibleStart until visibleStart + 8).all { beat ->
            readyByBeat[beat]?.containsAll(leads) == true
        }
    }

    private fun advanceReadyFrontier() {
        val start = firstBeat ?: return
        var next = readyThrough + 1
        while (readyByBeat[next]?.containsAll(leads) == true) {
            readyThrough = next
            next++
        }
        if (revealStartNanos == 0L && initialViewportReady()) {
            revealStartNanos = System.nanoTime().coerceAtLeast(1L)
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
    fun markLeadViewportReady(lead: String, liveScrollOffset: Double = heldScrollOffset ?: 0.0) {
        if (lead !in leads || complete) return
        completedLeads.add(lead)
        if (completedLeads.containsAll(leads)) {
            completedAtScrollOffset = liveScrollOffset
            complete = true
        }
    }

    fun isComplete(): Boolean = complete

    @Synchronized
    internal fun readyThroughForTest(): Int = readyThrough
}
