from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
main = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
test = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"

source = main.read_text()
if "ArrayBlockingQueue" not in source:
    source = source.replace(
        "import java.util.concurrent.ConcurrentHashMap\nimport java.util.concurrent.Executors",
        "import java.util.concurrent.ArrayBlockingQueue\n"
        "import java.util.concurrent.ConcurrentHashMap\n"
        "import java.util.concurrent.ThreadPoolExecutor\n"
        "import java.util.concurrent.TimeUnit"
    )
    old = """        // A small shared pool prevents one worker per ECG lead and keeps heavy
        // profile generation away from the UI/render thread.
        private val PROFILE_EXECUTOR = Executors.newFixedThreadPool(2) { task ->
            Thread(task, "ECG-waveform-cache").apply {
                isDaemon = true
                priority = (Thread.NORM_PRIORITY - 1).coerceAtLeast(Thread.MIN_PRIORITY)
            }
        }"""
    new = """        // A shared pool prevents one worker per ECG lead. Unlike
        // Executors.newFixedThreadPool(), this executor has a finite queue:
        // under a burst of cache misses it rejects excess preparation work
        // instead of retaining an unbounded backlog. Rejected work is retried
        // on a later cache lookup; waveform sampling itself remains non-blocking.
        const val PROFILE_WORKER_COUNT = 2
        const val PROFILE_QUEUE_CAPACITY = 128

        private val PROFILE_EXECUTOR = createProfileExecutor(
            PROFILE_WORKER_COUNT,
            PROFILE_QUEUE_CAPACITY
        )

        private fun createProfileExecutor(
            workerCount: Int,
            queueCapacity: Int
        ): ThreadPoolExecutor {
            require(workerCount >= 1)
            require(queueCapacity >= 1)
            return ThreadPoolExecutor(
                workerCount,
                workerCount,
                0L,
                TimeUnit.MILLISECONDS,
                ArrayBlockingQueue(queueCapacity),
                { task ->
                    Thread(task, "ECG-waveform-cache").apply {
                        isDaemon = true
                        priority = (Thread.NORM_PRIORITY - 1).coerceAtLeast(Thread.MIN_PRIORITY)
                    }
                },
                ThreadPoolExecutor.AbortPolicy()
            )
        }

        /** Factory exposed internally for deterministic bounded-queue tests. */
        internal fun createProfileExecutorForTest(
            workerCount: Int,
            queueCapacity: Int
        ): ThreadPoolExecutor = createProfileExecutor(workerCount, queueCapacity)"""
    if old not in source:
        raise SystemExit("Expected executor block not found; refusing to patch")
    source = source.replace(old, new)
    main.write_text(source)

test_source = test.read_text()
if "profileExecutorRejectsExcessWorkWithoutRunningItOnCallerThread" not in test_source:
    addition = """

    @Test
    fun profileExecutorRejectsExcessWorkWithoutRunningItOnCallerThread() {
        val executor = EcgWaveformCache.createProfileExecutorForTest(
            workerCount = 1,
            queueCapacity = 1
        )
        val workerStarted = CountDownLatch(1)
        val releaseWorker = CountDownLatch(1)
        val callerThread = Thread.currentThread()
        val rejectedTaskRanOnCaller = java.util.concurrent.atomic.AtomicBoolean(false)

        try {
            executor.execute {
                workerStarted.countDown()
                releaseWorker.await(5, TimeUnit.SECONDS)
            }
            assertTrue("Worker did not start", workerStarted.await(5, TimeUnit.SECONDS))

            executor.execute { /* occupy the single queue slot */ }
            assertEquals("Queue must not exceed configured capacity", 1, executor.queue.size)

            var rejected = false
            try {
                executor.execute {
                    rejectedTaskRanOnCaller.set(Thread.currentThread() === callerThread)
                }
            } catch (_: java.util.concurrent.RejectedExecutionException) {
                rejected = true
            }

            assertTrue("Excess task should be rejected at the queue limit", rejected)
            assertFalse(
                "Rejected profile work must never fall back onto the caller/UI thread",
                rejectedTaskRanOnCaller.get()
            )
            assertEquals("Queue must remain bounded", 1, executor.queue.size)
        } finally {
            releaseWorker.countDown()
            executor.shutdownNow()
            executor.awaitTermination(5, TimeUnit.SECONDS)
        }
    }

    @Test
    fun sharedProfileExecutorUsesFiniteQueueConfiguration() {
        assertEquals(2, EcgWaveformCache.PROFILE_WORKER_COUNT)
        assertEquals(128, EcgWaveformCache.PROFILE_QUEUE_CAPACITY)
    }
"""
    pos = test_source.rfind("\n}")
    if pos < 0:
        raise SystemExit("Could not find test class closing brace")
    test.write_text(test_source[:pos] + addition + test_source[pos:])

print("Applied bounded waveform executor and regression tests.")
