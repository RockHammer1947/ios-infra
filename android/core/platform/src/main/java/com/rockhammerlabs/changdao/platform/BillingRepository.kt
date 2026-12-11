package com.rockhammerlabs.changdao.platform

import android.app.Activity
import android.content.Context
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
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

const val FullAccessProductId = "full_access"

data class BillingState(
    val connected: Boolean = false,
    val loading: Boolean = true,
    val unlocked: Boolean = false,
    val price: String = "$2.99",
    val productAvailable: Boolean = false,
    val message: String? = null,
    val messageIsError: Boolean = false,
) {
    val canPurchase: Boolean
        get() = connected && productAvailable && !loading && !unlocked
}

class BillingRepository(
    context: Context,
    private val entitlements: EntitlementRepository,
) : AutoCloseable {
    private val appContext = context.applicationContext
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val _state = MutableStateFlow(
        BillingState(price = appContext.getString(R.string.fallback_full_access_price)),
    )
    val state: StateFlow<BillingState> = _state.asStateFlow()
    private var productDetails: ProductDetails? = null

    private val client = BillingClient.newBuilder(appContext)
        .setListener { result, purchases -> handlePurchasesUpdated(result, purchases) }
        .enablePendingPurchases(
            PendingPurchasesParams.newBuilder().enableOneTimeProducts().build(),
        )
        .enableAutoServiceReconnection()
        .build()

    fun connect(cachedUnlocked: Boolean) {
        _state.value = _state.value.copy(
            unlocked = cachedUnlocked,
            loading = true,
            message = null,
            messageIsError = false,
        )
        if (client.isReady) {
            _state.value = _state.value.copy(connected = true)
            refresh(userInitiated = false)
            return
        }
        if (!shouldStartBillingConnection(client.connectionState)) return
        client.startConnection(object : BillingClientStateListener {
            override fun onBillingSetupFinished(result: BillingResult) {
                if (result.responseCode == BillingClient.BillingResponseCode.OK) {
                    _state.value = _state.value.copy(connected = true)
                    refresh(userInitiated = false)
                } else if (client.isReady) {
                    _state.value = _state.value.copy(connected = true)
                    refresh(userInitiated = false)
                } else {
                    _state.value = _state.value.copy(
                        connected = false,
                        loading = false,
                        message = null,
                        messageIsError = false,
                    )
                }
            }

            override fun onBillingServiceDisconnected() {
                _state.value = _state.value.copy(connected = false, loading = false)
            }
        })
    }

    fun refresh(userInitiated: Boolean = true) {
        if (!client.isReady) {
            if (shouldStartBillingConnection(client.connectionState)) {
                connect(_state.value.unlocked)
            } else if (userInitiated) {
                _state.value = _state.value.copy(
                    loading = false,
                    message = appContext.getString(R.string.billing_not_ready),
                    messageIsError = true,
                )
            }
            return
        }
        _state.value = _state.value.copy(
            connected = true,
            loading = true,
            message = null,
            messageIsError = false,
        )
        queryProduct()
        client.queryPurchasesAsync(
            QueryPurchasesParams.newBuilder()
                .setProductType(BillingClient.ProductType.INAPP)
                .build(),
        ) { result, purchases ->
            if (result.responseCode == BillingClient.BillingResponseCode.OK) {
                processPurchases(purchases)
            } else if (!userInitiated) {
                _state.value = _state.value.copy(loading = false)
            } else {
                _state.value = _state.value.copy(
                    loading = false,
                    message = appContext.getString(R.string.restore_failed, result.responseCode),
                    messageIsError = true,
                )
            }
        }
    }

    fun launchPurchase(activity: Activity): Boolean {
        val product = productDetails ?: run {
            _state.value = _state.value.copy(
                loading = false,
                message = appContext.getString(R.string.billing_not_ready),
                messageIsError = true,
            )
            return false
        }
        val offer = product.oneTimePurchaseOfferDetailsList?.firstOrNull()
        val productParams = BillingFlowParams.ProductDetailsParams.newBuilder()
            .setProductDetails(product)
            .apply { offer?.offerToken?.let(::setOfferToken) }
            .build()
        _state.value = _state.value.copy(loading = true, message = null, messageIsError = false)
        val result = client.launchBillingFlow(
            activity,
            BillingFlowParams.newBuilder()
                .setProductDetailsParamsList(listOf(productParams))
                .build(),
        )
        if (result.responseCode != BillingClient.BillingResponseCode.OK) {
            _state.value = _state.value.copy(
                loading = false,
                message = appContext.getString(R.string.purchase_failed, result.responseCode),
                messageIsError = true,
            )
        }
        return result.responseCode == BillingClient.BillingResponseCode.OK
    }

    private fun handlePurchasesUpdated(result: BillingResult, purchases: List<Purchase>?) {
        when (result.responseCode) {
            BillingClient.BillingResponseCode.OK -> processPurchases(purchases.orEmpty())
            BillingClient.BillingResponseCode.USER_CANCELED -> {
                _state.value = _state.value.copy(loading = false, message = null, messageIsError = false)
            }
            else -> _state.value = _state.value.copy(
                loading = false,
                message = appContext.getString(R.string.purchase_failed, result.responseCode),
                messageIsError = true,
            )
        }
    }

    private fun queryProduct() {
        val product = QueryProductDetailsParams.Product.newBuilder()
            .setProductId(FullAccessProductId)
            .setProductType(BillingClient.ProductType.INAPP)
            .build()
        client.queryProductDetailsAsync(
            QueryProductDetailsParams.newBuilder().setProductList(listOf(product)).build(),
        ) { result, detailsResult ->
            if (result.responseCode != BillingClient.BillingResponseCode.OK) return@queryProductDetailsAsync
            val details = detailsResult.productDetailsList.firstOrNull()
            val price = details?.oneTimePurchaseOfferDetailsList
                ?.firstOrNull()
                ?.formattedPrice
                ?: _state.value.price
            productDetails = details
            _state.value = _state.value.copy(
                connected = true,
                productAvailable = details != null,
                price = price,
            )
        }
    }

    private fun processPurchases(purchases: List<Purchase>) {
        val purchase = purchases.firstOrNull {
            FullAccessProductId in it.products && it.purchaseState == Purchase.PurchaseState.PURCHASED
        }
        val pendingPurchase = purchases.firstOrNull {
            FullAccessProductId in it.products && it.purchaseState == Purchase.PurchaseState.PENDING
        }
        if (purchase == null && pendingPurchase != null) {
            _state.value = _state.value.copy(
                connected = true,
                unlocked = false,
                loading = false,
                message = appContext.getString(R.string.purchase_pending),
                messageIsError = false,
            )
            scope.launch { entitlements.cacheFullAccess(false) }
            return
        }

        val unlocked = purchase != null
        _state.value = _state.value.copy(
            connected = true,
            unlocked = unlocked,
            loading = purchase != null && !purchase.isAcknowledged,
            message = null,
            messageIsError = false,
        )
        scope.launch { entitlements.cacheFullAccess(unlocked) }

        if (purchase != null && !purchase.isAcknowledged) {
            client.acknowledgePurchase(
                AcknowledgePurchaseParams.newBuilder()
                    .setPurchaseToken(purchase.purchaseToken)
                    .build(),
            ) { result ->
                if (result.responseCode == BillingClient.BillingResponseCode.OK) {
                    _state.value = _state.value.copy(loading = false)
                } else {
                    _state.value = _state.value.copy(
                        loading = false,
                        message = appContext.getString(
                            R.string.purchase_confirmation_failed,
                            result.responseCode,
                        ),
                        messageIsError = true,
                    )
                }
            }
            return
        }
    }

    override fun close() {
        client.endConnection()
        scope.cancel()
    }
}

internal fun shouldStartBillingConnection(connectionState: Int): Boolean =
    connectionState == BillingClient.ConnectionState.DISCONNECTED
