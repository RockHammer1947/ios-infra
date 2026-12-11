package com.rockhammerlabs.zhuangzi

import com.rockhammerlabs.classics.purchases.PurchaseMessage
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class PurchaseStatusTextTest {
    @Test fun cancellationMakesItClearTheUserCanTryAgain() {
        assertEquals("Purchase canceled. You can try again anytime.",
            zhuangziPurchaseStatusText(PurchaseMessage.PurchaseCancelled, chinese = false))
        assertEquals("购买已取消，想解锁时可以再试。",
            zhuangziPurchaseStatusText(PurchaseMessage.PurchaseCancelled, chinese = true))
    }

    @Test fun restorationExplainsTheFullBookIsUnlocked() {
        assertEquals("Purchase restored. The full book is unlocked.",
            zhuangziPurchaseStatusText(PurchaseMessage.Restored, chinese = false))
        assertEquals("已恢复购买，全书已解锁。",
            zhuangziPurchaseStatusText(PurchaseMessage.Restored, chinese = true))
    }

    @Test fun everyStoreStatusHasReaderFacingCopyInBothLanguages() {
        PurchaseMessage.entries.forEach { message ->
            listOf(false, true).forEach { chinese ->
                val text = zhuangziPurchaseStatusText(message, chinese)
                assertFalse(text.isBlank())
                assertFalse(text == message.name)
                assertFalse(text.startsWith("Store status:") || text.startsWith("商店状态："))
            }
        }
    }
}
