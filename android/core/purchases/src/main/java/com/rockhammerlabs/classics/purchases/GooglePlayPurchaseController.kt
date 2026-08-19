package com.rockhammerlabs.classics.purchases

import android.app.Activity
import android.content.Context
import android.content.SharedPreferences
import com.android.billingclient.api.AcknowledgePurchaseParams
import com.android.billingclient.api.BillingClient
import com.android.billingclient.api.BillingClientStateListener
import com.android.billingclient.api.BillingFlowParams
import com.android.billingclient.api.BillingResult
import com.android.billingclient.api.PendingPurchasesParams
import com.android.billingclient.api.ProductDetails
import com.android.billingclient.api.Purchase
import com.android.billingclient.api.QueryProductDetailsParams
import com.android.billingclient.api.QueryPurchasesParams
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class PurchaseConfiguration(
    val productId: String,
    val fallbackPrice: String,
)

enum class PurchaseMessage {
    BillingUnavailable,
    PurchaseCancelled,
    PurchasePending,
    PurchaseFailed,
    RestoreFailed,
    Restored,
    NothingToRestore,
    ConfirmationFailed,
}

data class PurchaseState(
    val connected: Boolean = false,
    val loading: Boolean = false,
    val purchasing: Boolean = false,
    val productAvailable: Boolean = false,
    val unlocked: Boolean = false,
    val price: String,
    val message: PurchaseMessage? = null,
)

interface PurchaseEntitlementStore {
    fun cachedFullAccess(): Boolean
    fun cacheFullAccess(unlocked: Boolean)
}

class SharedPreferencesPurchaseEntitlementStore(
    private val preferences: SharedPreferences,
    private val key: String,
) : PurchaseEntitlementStore {
    override fun cachedFullAccess(): Boolean = preferences.getBoolean(key, false)

    override fun cacheFullAccess(unlocked: Boolean) {
        preferences.edit().putBoolean(key, unlocked).apply()
    }
}

object PurchaseAvailabilityPolicy {
    fun canPurchase(state: PurchaseState): Boolean =
        !state.unlocked && state.productAvailable && !state.loading && !state.purchasing
}

class GooglePlayPurchaseController(
    context: Context,
    private val configuration: PurchaseConfiguration,
    private val entitlements: PurchaseEntitlementStore,
) : AutoCloseable {
    private val appContext = context.applicationContext
    private val _state = MutableStateFlow(
        PurchaseState(
            unlocked = entitlements.cachedFullAccess(),
            price = configuration.fallbackPrice,
        ),
    )
    val state: StateFlow<PurchaseState> = _state.asStateFlow()
    private var productDetails: ProductDetails? = null

    private val client = BillingClient.newBuilder(appContext)
        .setListener(::handlePurchasesUpdated)
        .enablePendingPurchases(
            PendingPurchasesParams.newBuilder().enableOneTimeProducts().build(),
        )
        .enableAutoServiceReconnection()
        .build()

    fun connect() {
        _state.value = _state.value.copy(loading = true, message = null)
        if (client.isReady) {
            refresh(userInitiated = false)
            return
        }
        client.startConnection(object : BillingClientStateListener {
            override fun onBillingSetupFinished(result: BillingResult) {
                if (result.responseCode == BillingClient.BillingResponseCode.OK) {
                    _state.value = _state.value.copy(connected = true)
                    refresh(userInitiated = false)
                } else {
                    _state.value = _state.value.copy(loading = false)
                }
            }

            override fun onBillingServiceDisconnected() {
                _state.value = _state.value.copy(connected = false)
            }
        })
    }

    fun refresh(userInitiated: Boolean = true) {
        if (!client.isReady) {
            _state.value = _state.value.copy(
                loading = false,
                message = if (userInitiated) PurchaseMessage.BillingUnavailable else null,
            )
            return
        }
        _state.value = _state.value.copy(loading = true, message = null)
        queryProduct()
        client.queryPurchasesAsync(
            QueryPurchasesParams.newBuilder()
                .setProductType(BillingClient.ProductType.INAPP)
                .build(),
        ) { result, purchases ->
            if (result.responseCode == BillingClient.BillingResponseCode.OK) {
                processPurchases(purchases, restoring = userInitiated)
            } else {
                _state.value = _state.value.copy(
                    loading = false,
                    message = if (userInitiated) PurchaseMessage.RestoreFailed else null,
                )
            }
        }
    }

    fun launchPurchase(activity: Activity): Boolean {
        val details = productDetails ?: run {
            _state.value = _state.value.copy(message = PurchaseMessage.BillingUnavailable)
            return false
        }
        val productParams = BillingFlowParams.ProductDetailsParams.newBuilder()
            .setProductDetails(details)
            .apply {
                details.oneTimePurchaseOfferDetailsList?.firstOrNull()?.offerToken?.let(::setOfferToken)
            }
            .build()
        _state.value = _state.value.copy(purchasing = true, message = null)
        val result = client.launchBillingFlow(
            activity,
            BillingFlowParams.newBuilder().setProductDetailsParamsList(listOf(productParams)).build(),
        )
        if (result.responseCode != BillingClient.BillingResponseCode.OK) {
            _state.value = _state.value.copy(purchasing = false, message = PurchaseMessage.PurchaseFailed)
        }
        return result.responseCode == BillingClient.BillingResponseCode.OK
    }

    private fun queryProduct() {
        val product = QueryProductDetailsParams.Product.newBuilder()
            .setProductId(configuration.productId)
            .setProductType(BillingClient.ProductType.INAPP)
            .build()
        client.queryProductDetailsAsync(
            QueryProductDetailsParams.newBuilder().setProductList(listOf(product)).build(),
        ) { result, detailsResult ->
            if (result.responseCode != BillingClient.BillingResponseCode.OK) return@queryProductDetailsAsync
            productDetails = detailsResult.productDetailsList.firstOrNull()
            val price = productDetails?.oneTimePurchaseOfferDetailsList
                ?.firstOrNull()
                ?.formattedPrice
                ?: configuration.fallbackPrice
            _state.value = _state.value.copy(productAvailable = productDetails != null, price = price)
        }
    }

    private fun handlePurchasesUpdated(result: BillingResult, purchases: List<Purchase>?) {
        when (result.responseCode) {
            BillingClient.BillingResponseCode.OK -> processPurchases(purchases.orEmpty(), restoring = false)
            BillingClient.BillingResponseCode.USER_CANCELED -> _state.value = _state.value.copy(
                purchasing = false,
                message = PurchaseMessage.PurchaseCancelled,
            )
            else -> _state.value = _state.value.copy(
                purchasing = false,
                message = PurchaseMessage.PurchaseFailed,
            )
        }
    }

    private fun processPurchases(purchases: List<Purchase>, restoring: Boolean) {
        val purchased = purchases.firstOrNull { purchase ->
            configuration.productId in purchase.products &&
                purchase.purchaseState == Purchase.PurchaseState.PURCHASED
        }
        val pending = purchases.any { purchase ->
            configuration.productId in purchase.products &&
                purchase.purchaseState == Purchase.PurchaseState.PENDING
        }
        if (purchased == null) {
            entitlements.cacheFullAccess(false)
            _state.value = _state.value.copy(
                unlocked = false,
                loading = false,
                purchasing = false,
                message = when {
                    pending -> PurchaseMessage.PurchasePending
                    restoring -> PurchaseMessage.NothingToRestore
                    else -> null
                },
            )
            return
        }
        entitlements.cacheFullAccess(true)
        _state.value = _state.value.copy(
            unlocked = true,
            loading = !purchased.isAcknowledged,
            purchasing = false,
            message = if (restoring) PurchaseMessage.Restored else null,
        )
        if (!purchased.isAcknowledged) acknowledge(purchased)
    }

    private fun acknowledge(purchase: Purchase) {
        client.acknowledgePurchase(
            AcknowledgePurchaseParams.newBuilder()
                .setPurchaseToken(purchase.purchaseToken)
                .build(),
        ) { result ->
            _state.value = _state.value.copy(
                loading = false,
                message = if (result.responseCode == BillingClient.BillingResponseCode.OK) {
                    null
                } else {
                    PurchaseMessage.ConfirmationFailed
                },
            )
        }
    }

    override fun close() {
        client.endConnection()
    }
}
