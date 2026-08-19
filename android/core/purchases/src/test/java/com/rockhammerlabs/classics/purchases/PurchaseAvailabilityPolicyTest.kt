package com.rockhammerlabs.classics.purchases

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PurchaseAvailabilityPolicyTest {
    @Test
    fun `purchase availability never depends on free-story progress`() {
        val available = PurchaseState(
            productAvailable = true,
            price = "\$2.99",
        )

        assertTrue(PurchaseAvailabilityPolicy.canPurchase(available))
        assertFalse(PurchaseAvailabilityPolicy.canPurchase(available.copy(unlocked = true)))
        assertFalse(PurchaseAvailabilityPolicy.canPurchase(available.copy(purchasing = true)))
    }
}
