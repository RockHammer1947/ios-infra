package com.rockhammerlabs.changdao.platform

import com.android.billingclient.api.BillingClient
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BillingStateTest {
    @Test
    fun `purchase is available only for a ready locked Play product`() {
        val ready = BillingState(
            connected = true,
            loading = false,
            unlocked = false,
            productAvailable = true,
        )

        assertTrue(ready.canPurchase)
        assertFalse(ready.copy(connected = false).canPurchase)
        assertFalse(ready.copy(loading = true).canPurchase)
        assertFalse(ready.copy(unlocked = true).canPurchase)
        assertFalse(ready.copy(productAvailable = false).canPurchase)
    }

    @Test
    fun `billing connection starts only while disconnected`() {
        assertTrue(shouldStartBillingConnection(BillingClient.ConnectionState.DISCONNECTED))
        assertFalse(shouldStartBillingConnection(BillingClient.ConnectionState.CONNECTING))
        assertFalse(shouldStartBillingConnection(BillingClient.ConnectionState.CONNECTED))
        assertFalse(shouldStartBillingConnection(BillingClient.ConnectionState.CLOSED))
    }
}
