package com.rockhammerlabs.classics.purchases

import org.junit.Assert.*
import org.junit.Test

class PurchaseUpdatePolicyTest {
    private val fresh = PurchaseState(price = "$5.99", purchasing = true)

    @Test fun `pending incremental event never grants new access`() {
        val next = PurchaseUpdatePolicy.apply(fresh, false, true, false, false, false)
        assertFalse(next.unlocked)
        assertFalse(next.purchasing)
        assertEquals(PurchaseMessage.PurchasePending, next.message)
    }

    @Test fun `pending incremental event cannot revoke previously owned access`() {
        val next = PurchaseUpdatePolicy.apply(fresh.copy(unlocked = true), false, true, false, false, false)
        assertTrue(next.unlocked)
    }

    @Test fun `empty or unrelated incremental event is not an ownership snapshot`() {
        val next = PurchaseUpdatePolicy.apply(fresh.copy(unlocked = true), false, false, false, false, false)
        assertTrue(next.unlocked)
        assertFalse(next.purchasing)
    }

    @Test fun `successful authoritative empty query revokes stale cached access`() {
        val next = PurchaseUpdatePolicy.apply(fresh.copy(unlocked = true), false, false, false, true, true)
        assertFalse(next.unlocked)
        assertEquals(PurchaseMessage.NothingToRestore, next.message)
    }

    @Test fun `confirmed purchase grants access while acknowledgement is pending`() {
        val next = PurchaseUpdatePolicy.apply(fresh, true, false, true, false, false)
        assertTrue(next.unlocked)
        assertTrue(next.loading)
        assertFalse(next.purchasing)
    }

    @Test fun `restore and duplicate confirmed updates remain one permanent entitlement`() {
        val restored = PurchaseUpdatePolicy.apply(fresh, true, false, false, true, true)
        assertTrue(restored.unlocked)
        assertEquals(PurchaseMessage.Restored, restored.message)
        val duplicate = PurchaseUpdatePolicy.apply(restored, true, false, false, false, false)
        assertTrue(duplicate.unlocked)
        assertFalse(duplicate.loading)
    }
}
