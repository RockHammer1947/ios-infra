package com.rockhammerlabs.classics.purchases

/** Purchase listeners report changes, not the complete set of owned products.
 * Only a successful queryPurchasesAsync snapshot may revoke an offline cache.
 */
internal object PurchaseUpdatePolicy {
    fun apply(
        previous: PurchaseState,
        purchased: Boolean,
        pending: Boolean,
        acknowledgementRequired: Boolean,
        authoritativeSnapshot: Boolean,
        restoring: Boolean,
    ): PurchaseState = previous.copy(
        unlocked = purchased || (!authoritativeSnapshot && previous.unlocked),
        loading = purchased && acknowledgementRequired,
        purchasing = false,
        message = when {
            purchased && restoring -> PurchaseMessage.Restored
            purchased -> null
            pending -> PurchaseMessage.PurchasePending
            authoritativeSnapshot && restoring -> PurchaseMessage.NothingToRestore
            else -> null
        },
    )
}
