package com.rockhammerlabs.zhuangzi

import com.rockhammerlabs.classics.purchases.PurchaseMessage

internal fun zhuangziPurchaseStatusText(message: PurchaseMessage, chinese: Boolean): String = when (message) {
    PurchaseMessage.BillingUnavailable -> if (chinese) "暂时无法购买，请稍后再试。"
        else "Purchases are unavailable right now. Please try again later."
    PurchaseMessage.PurchaseCancelled -> if (chinese) "购买已取消，想解锁时可以再试。"
        else "Purchase canceled. You can try again anytime."
    PurchaseMessage.PurchasePending -> if (chinese) "付款还在处理中。完成后将自动解锁全书。"
        else "Payment is pending. The full book will unlock once it goes through."
    PurchaseMessage.PurchaseFailed -> if (chinese) "购买未完成，请重试。"
        else "The purchase didn’t go through. Please try again."
    PurchaseMessage.RestoreFailed -> if (chinese) "暂时无法恢复购买。请检查网络后再试。"
        else "We couldn’t restore your purchase. Check your connection and try again."
    PurchaseMessage.Restored -> if (chinese) "已恢复购买，全书已解锁。"
        else "Purchase restored. The full book is unlocked."
    PurchaseMessage.NothingToRestore -> if (chinese) "此 Google Play 账号没有可恢复的购买。请确认使用了购买时的账号。"
        else "No purchase was found for this Google Play account. Check that you’re using the account you bought it with."
    PurchaseMessage.ConfirmationFailed -> if (chinese) "Google Play 尚未确认这笔购买。请稍后再试恢复购买，不必重新付款。"
        else "Google Play hasn’t confirmed this purchase yet. Try Restore Purchases later instead of buying again."
}
