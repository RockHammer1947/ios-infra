package com.rockhammerlabs.changdao.platform

/** Process-local latest-wins gate; pending speech is intentionally not restored after relaunch. */
internal class PendingSpeechGate<T> {
    private var pending: T? = null

    @Synchronized
    fun replace(value: T) {
        pending = value
    }

    @Synchronized
    fun cancel() {
        pending = null
    }

    @Synchronized
    fun takeWhenReadyIf(isStillEligible: (T) -> Boolean): T? {
        val value = pending
        pending = null
        return value?.takeIf(isStillEligible)
    }
}
