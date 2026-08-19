package com.rockhammerlabs.zhuangzi

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AutoStories
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.outlined.Explore
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.rockhammerlabs.classics.purchases.GooglePlayPurchaseController
import com.rockhammerlabs.classics.purchases.PurchaseAvailabilityPolicy
import com.rockhammerlabs.classics.purchases.PurchaseConfiguration
import com.rockhammerlabs.classics.purchases.PurchaseMessage
import com.rockhammerlabs.classics.purchases.PurchaseState
import com.rockhammerlabs.classics.purchases.SharedPreferencesPurchaseEntitlementStore

private val Ink = Color(0xFF090C13)
private val RaisedInk = Color(0xFF131721)
private val Parchment = Color(0xFFE8E0C7)
private val Muted = Color(0xFF9EA3AB)
private val Jade = Color(0xFF5CB8A6)
private val Ember = Color(0xFFE08C4F)

private enum class RootTab(val title: String, val icon: ImageVector) {
    Wander("Wander", Icons.Outlined.Explore),
    Stories("Stories", Icons.Outlined.AutoStories),
    Saved("Saved", Icons.Outlined.BookmarkBorder),
    Settings("Settings", Icons.Outlined.Tune),
}

@Composable
fun ZhuangziApp() {
    MaterialTheme(
        colorScheme = MaterialTheme.colorScheme.copy(
            primary = Jade,
            background = Ink,
            surface = RaisedInk,
            onBackground = Parchment,
            onSurface = Parchment,
        ),
    ) {
        var selectedTab by remember { mutableStateOf(RootTab.Wander) }
        var selectedParable by remember { mutableStateOf<ParableSummary?>(null) }
        val context = LocalContext.current
        val savedStore = remember(context) { SavedParableStore(context) }
        val savedIDs = savedStore.state.ids
        val purchases = remember(context) {
            GooglePlayPurchaseController(
                context = context,
                configuration = PurchaseConfiguration(
                    productId = "zhuangzi_full_access",
                    fallbackPrice = "\$2.99",
                ),
                entitlements = SharedPreferencesPurchaseEntitlementStore(
                    preferences = context.getSharedPreferences("zhuangzi-purchases", Context.MODE_PRIVATE),
                    key = "full-access",
                ),
            )
        }
        val purchaseState by purchases.state.collectAsState()
        DisposableEffect(purchases) {
            purchases.connect()
            onDispose { purchases.close() }
        }
        Scaffold(
            containerColor = Ink,
            bottomBar = {
                NavigationBar(containerColor = RaisedInk) {
                    RootTab.entries.forEach { tab ->
                        NavigationBarItem(
                            selected = selectedTab == tab,
                            onClick = {
                                selectedParable = null
                                selectedTab = tab
                            },
                            icon = { Icon(tab.icon, contentDescription = null) },
                            label = { Text(tab.title) },
                        )
                    }
                }
            },
        ) { padding ->
            Box(Modifier.fillMaxSize().background(Ink).padding(padding)) {
                selectedParable?.let { parable ->
                    ParableDevelopmentScreen(
                        parable = parable,
                        isSaved = parable.id in savedIDs,
                        onToggleSaved = { savedStore.toggle(parable) },
                        onBack = { selectedParable = null },
                    )
                } ?: when (selectedTab) {
                    RootTab.Wander -> WanderScreen(onOpen = { selectedParable = it })
                    RootTab.Stories -> StoriesScreen(onOpen = { selectedParable = it })
                    RootTab.Saved -> SavedScreen(
                        parables = DevelopmentCatalog.featured.filter { it.id in savedIDs },
                        onOpen = { selectedParable = it },
                    )
                    RootTab.Settings -> SettingsScreen(
                        purchaseState = purchaseState,
                        onPurchase = {
                            context.findActivity()?.let(purchases::launchPurchase)
                        },
                        onRestore = { purchases.refresh(userInitiated = true) },
                    )
                }
            }
        }
    }
}

@Composable
private fun WanderScreen(onOpen: (ParableSummary) -> Unit) {
    val featured = DevelopmentCatalog.featured.first()
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 22.dp),
        verticalArrangement = Arrangement.spacedBy(22.dp),
    ) {
        item { Spacer(Modifier.height(18.dp)) }
        item {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Z H U A N G Z I", color = Jade, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Wander beyond\nthe familiar.",
                    color = Parchment,
                    fontFamily = FontFamily.Serif,
                    fontSize = 38.sp,
                    lineHeight = 42.sp,
                )
            }
        }
        item {
            Card(
                modifier = Modifier.fillMaxWidth().clickable { onOpen(featured) },
                shape = RoundedCornerShape(28.dp),
                colors = CardDefaults.cardColors(containerColor = RaisedInk),
            ) {
                Column(Modifier.padding(22.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                    Text("FEATURED PARABLE", color = Ember, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(42.dp))
                    Text(featured.title, color = Parchment, fontFamily = FontFamily.Serif, fontSize = 30.sp)
                    Text("${featured.chapterTitle}  ·  ${featured.estimatedMinutes} min", color = Muted, fontSize = 12.sp)
                }
            }
        }
        item { Text("Paths to wander", color = Parchment, fontSize = 20.sp, fontWeight = FontWeight.SemiBold) }
        items(listOf("Freedom", "Transformation", "Usefulness", "Perspective")) { theme ->
            Row(
                Modifier.fillMaxWidth().background(RaisedInk, RoundedCornerShape(16.dp)).padding(17.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Box(Modifier.size(7.dp).background(Ember, CircleShape))
                Text(theme, color = Parchment, fontWeight = FontWeight.Medium)
            }
        }
        item {
            Text(
                "The complete 33-chapter English edition remains release-gated until editorial approval.",
                color = Muted,
                fontSize = 12.sp,
                modifier = Modifier.padding(vertical = 12.dp),
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun StoriesScreen(onOpen: (ParableSummary) -> Unit) {
    var search by remember { mutableStateOf("") }
    var theme by remember { mutableStateOf<String?>(null) }
    val results = ParableAtlas.filter(DevelopmentCatalog.featured, AtlasQuery(text = search, theme = theme))
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 22.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item { Spacer(Modifier.height(18.dp)) }
        item { Text("Parable Atlas", color = Parchment, fontFamily = FontFamily.Serif, fontSize = 34.sp) }
        item { Text("Enter through a story, a voice, or a question.", color = Muted) }
        item {
            OutlinedTextField(
                value = search,
                onValueChange = { search = it },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("Story, person, or alias") },
                singleLine = true,
            )
        }
        item {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { FilterChip(selected = theme == null, onClick = { theme = null }, label = { Text("All") }) }
                items(listOf("Freedom", "Transformation", "Usefulness", "Perspective")) { candidate ->
                    FilterChip(
                        selected = theme == candidate,
                        onClick = { theme = candidate },
                        label = { Text(candidate) },
                    )
                }
            }
        }
        items(results, key = ParableSummary::id) { parable ->
            Card(
                modifier = Modifier.fillMaxWidth().clickable { onOpen(parable) },
                colors = CardDefaults.cardColors(containerColor = RaisedInk),
                shape = RoundedCornerShape(17.dp),
            ) {
                Row(
                    Modifier.padding(15.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(14.dp),
                ) {
                    Surface(shape = CircleShape, color = if (parable.isFree) Jade else RaisedInk, modifier = Modifier.size(42.dp)) {
                        Box(contentAlignment = Alignment.Center) {
                            Icon(
                                if (parable.isFree) Icons.Outlined.AutoStories else Icons.Outlined.Lock,
                                contentDescription = null,
                                tint = Ink,
                            )
                        }
                    }
                    Column(Modifier.weight(1f)) {
                        Text(parable.title, color = Parchment, fontWeight = FontWeight.SemiBold)
                        Text("${parable.division.title} · ${parable.estimatedMinutes} min", color = Muted, fontSize = 12.sp)
                    }
                }
            }
        }
    }
}

@Composable
private fun ParableDevelopmentScreen(
    parable: ParableSummary,
    isSaved: Boolean,
    onToggleSaved: () -> Unit,
    onBack: () -> Unit,
) {
    var disclosure by remember { mutableStateOf(OriginalTextDisclosure()) }
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 22.dp),
        verticalArrangement = Arrangement.spacedBy(18.dp),
    ) {
        item {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                TextButton(onClick = onBack) { Text("Back") }
                Spacer(Modifier.weight(1f))
                TextButton(onClick = onToggleSaved) {
                    Icon(
                        if (isSaved) Icons.Filled.Bookmark else Icons.Outlined.BookmarkBorder,
                        contentDescription = if (isSaved) "Remove Bookmark" else "Add Bookmark",
                    )
                }
            }
        }
        item { Text(parable.division.title.uppercase(), color = Jade, fontSize = 12.sp) }
        item { Text(parable.title, color = Parchment, fontFamily = FontFamily.Serif, fontSize = 38.sp) }
        item { Text(parable.chapterTitle, color = Muted) }
        item {
            Card(colors = CardDefaults.cardColors(containerColor = RaisedInk)) {
                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("Editorial gate active", color = Ember, fontWeight = FontWeight.Bold)
                    Text(
                        "Story text is intentionally absent until the Chinese master is approved and the English edition is rewritten for Western readers.",
                        color = Parchment,
                    )
                }
            }
        }
        item {
            Card(
                modifier = Modifier.fillMaxWidth().clickable { disclosure = disclosure.toggled() },
                colors = CardDefaults.cardColors(containerColor = RaisedInk),
            ) {
                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("Original Text", color = Parchment, fontWeight = FontWeight.SemiBold)
                    if (disclosure.isExpanded) {
                        Text("Original Text will appear here after editorial approval.", color = Muted, fontSize = 12.sp)
                    }
                }
            }
        }
    }
}

@Composable
private fun SavedScreen(parables: List<ParableSummary>, onOpen: (ParableSummary) -> Unit) {
    if (parables.isNotEmpty()) {
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(horizontal = 22.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item { Spacer(Modifier.height(18.dp)) }
            item { Text("Saved", color = Parchment, fontFamily = FontFamily.Serif, fontSize = 34.sp) }
            items(parables, key = ParableSummary::id) { parable ->
                Card(
                    modifier = Modifier.fillMaxWidth().clickable { onOpen(parable) },
                    colors = CardDefaults.cardColors(containerColor = RaisedInk),
                ) {
                    Column(Modifier.padding(17.dp)) {
                        Text(parable.title, color = Parchment, fontWeight = FontWeight.SemiBold)
                        Text(parable.chapterTitle, color = Muted, fontSize = 12.sp)
                    }
                }
            }
        }
        return
    }
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Icon(Icons.Outlined.BookmarkBorder, contentDescription = null, tint = Jade, modifier = Modifier.size(42.dp))
            Text("No Saved Stories", color = Parchment, fontSize = 20.sp)
            Text("Save a passage or parable to return to it here.", color = Muted, fontSize = 12.sp)
        }
    }
}

@Composable
private fun SettingsScreen(
    purchaseState: PurchaseState,
    onPurchase: () -> Unit,
    onRestore: () -> Unit,
) {
    var analyticsEnabled by remember { mutableStateOf(true) }
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 22.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        item { Spacer(Modifier.height(18.dp)) }
        item { Text("Settings", color = Parchment, fontFamily = FontFamily.Serif, fontSize = 34.sp) }
        item { SettingsHeader("Narration") }
        item { SettingsRow("Narration Style", "Single Narrator") }
        item { SettingsRow("Narration Resources", "Not prepared") }
        item { SettingsHeader("Purchases") }
        item {
            Button(
                onClick = onPurchase,
                enabled = PurchaseAvailabilityPolicy.canPurchase(purchaseState),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Unlock Full Zhuangzi · ${purchaseState.price}")
            }
        }
        item {
            TextButton(
                onClick = onRestore,
                enabled = !purchaseState.loading,
                modifier = Modifier.fillMaxWidth(),
            ) { Text("Restore Purchases") }
        }
        purchaseState.message?.let { message ->
            item { Text(purchaseMessage(message), color = Muted, fontSize = 12.sp) }
        }
        if (purchaseState.unlocked) {
            item { Text("Full Zhuangzi unlocked", color = Jade, fontWeight = FontWeight.SemiBold) }
        }
        item { SettingsHeader("Privacy") }
        item {
            Row(Modifier.fillMaxWidth().padding(vertical = 9.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("Product Analytics", color = Parchment, modifier = Modifier.weight(1f))
                Switch(checked = analyticsEnabled, onCheckedChange = { analyticsEnabled = it })
            }
        }
        item { TextButton(onClick = {}, modifier = Modifier.fillMaxWidth()) { Text("Delete Product Analytics Data", color = Ember) } }
    }
}

private fun purchaseMessage(message: PurchaseMessage): String = when (message) {
    PurchaseMessage.BillingUnavailable -> "This purchase is not available in the current storefront."
    PurchaseMessage.PurchaseCancelled -> "Purchase cancelled."
    PurchaseMessage.PurchasePending -> "Purchase pending approval."
    PurchaseMessage.PurchaseFailed -> "The purchase could not be completed."
    PurchaseMessage.RestoreFailed -> "Purchases could not be restored."
    PurchaseMessage.Restored -> "Your purchase has been restored."
    PurchaseMessage.NothingToRestore -> "No previous purchase was found for this Google Account."
    PurchaseMessage.ConfirmationFailed -> "The purchase was made but confirmation is still pending."
}

private tailrec fun Context.findActivity(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.findActivity()
    else -> null
}

@Composable
private fun SettingsHeader(title: String) {
    Column(Modifier.padding(top = 14.dp)) {
        Text(title.uppercase(), color = Jade, fontSize = 11.sp, fontWeight = FontWeight.Bold)
        HorizontalDivider(Modifier.padding(top = 7.dp), color = Muted.copy(alpha = 0.2f))
    }
}

@Composable
private fun SettingsRow(title: String, value: String) {
    Row(Modifier.fillMaxWidth().padding(vertical = 9.dp)) {
        Text(title, color = Parchment, modifier = Modifier.weight(1f))
        Text(value, color = Muted)
    }
}
