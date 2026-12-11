package com.rockhammerlabs.classics.contracts

import kotlinx.serialization.Serializable

@Serializable
enum class AnalyticsDurationBucket {
    UnderThirtySeconds,
    ThirtySecondsToTwoMinutes,
    TwoToTenMinutes,
    TenToThirtyMinutes,
    OverThirtyMinutes,
    ;

    companion object {
        fun fromSeconds(seconds: Long): AnalyticsDurationBucket = when (seconds.coerceAtLeast(0)) {
            in 0..<30 -> UnderThirtySeconds
            in 30..<120 -> ThirtySecondsToTwoMinutes
            in 120..<600 -> TwoToTenMinutes
            in 600..<1_800 -> TenToThirtyMinutes
            else -> OverThirtyMinutes
        }
    }
}

@Serializable
enum class AnalyticsCompletionBucket { Started, Quarter, Half, ThreeQuarters, Completed }

@Serializable
enum class ProductAnalyticsEventName {
    AppOpened,
    ReadingSessionEnded,
    NarrationSessionEnded,
    SavedStateChanged,
    PurchaseFlowEnded,
    NarrationPreparationEnded,
}

@Serializable
enum class ProductAnalyticsOutcome {
    Saved,
    Removed,
    Purchased,
    Restored,
    Cancelled,
    Failed,
    Ready,
    Deferred,
    WaitingForWifi,
}

@Serializable
@ConsistentCopyVisibility
data class ProductAnalyticsEvent private constructor(
    val name: ProductAnalyticsEventName,
    val unitId: UnitId? = null,
    val readingMode: ReadingModeId? = null,
    val duration: AnalyticsDurationBucket? = null,
    val completion: AnalyticsCompletionBucket? = null,
    val outcome: ProductAnalyticsOutcome? = null,
) {
    companion object {
        fun appOpened() = ProductAnalyticsEvent(ProductAnalyticsEventName.AppOpened)

        fun readingSession(
            unitId: UnitId,
            mode: ReadingModeId,
            activeSeconds: Long,
            completionFraction: Double,
        ) = ProductAnalyticsEvent(
            name = ProductAnalyticsEventName.ReadingSessionEnded,
            unitId = unitId,
            readingMode = mode,
            duration = AnalyticsDurationBucket.fromSeconds(activeSeconds),
            completion = completionBucket(completionFraction),
        )

        fun narrationSession(
            unitId: UnitId,
            activeSeconds: Long,
            completionFraction: Double,
        ) = ProductAnalyticsEvent(
            name = ProductAnalyticsEventName.NarrationSessionEnded,
            unitId = unitId,
            readingMode = ReadingModeId.Narration,
            duration = AnalyticsDurationBucket.fromSeconds(activeSeconds),
            completion = completionBucket(completionFraction),
        )

        fun savedState(unitId: UnitId, isSaved: Boolean) = ProductAnalyticsEvent(
            name = ProductAnalyticsEventName.SavedStateChanged,
            unitId = unitId,
            outcome = if (isSaved) ProductAnalyticsOutcome.Saved else ProductAnalyticsOutcome.Removed,
        )

        private fun completionBucket(fraction: Double): AnalyticsCompletionBucket =
            when (fraction.coerceIn(0.0, 1.0)) {
                in 0.0..<0.25 -> AnalyticsCompletionBucket.Started
                in 0.25..<0.5 -> AnalyticsCompletionBucket.Quarter
                in 0.5..<0.75 -> AnalyticsCompletionBucket.Half
                in 0.75..<1.0 -> AnalyticsCompletionBucket.ThreeQuarters
                else -> AnalyticsCompletionBucket.Completed
            }
    }
}
