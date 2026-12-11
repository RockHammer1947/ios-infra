package com.rockhammerlabs.changdao.ui.screens

import androidx.activity.compose.LocalActivity
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.selection.selectable
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material3.Button
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import com.rockhammerlabs.changdao.BuildConfig
import com.rockhammerlabs.changdao.ChangDaoViewModel
import com.rockhammerlabs.changdao.R
import com.rockhammerlabs.changdao.platform.AppTheme
import com.rockhammerlabs.changdao.platform.BillingState
import com.rockhammerlabs.changdao.platform.ReaderPreferences
import com.rockhammerlabs.changdao.platform.SpeechState
import com.rockhammerlabs.changdao.platform.SpeechPhase
import com.rockhammerlabs.changdao.ui.components.ModelDownloadStatus

@Composable
fun SettingsScreen(
    model: ChangDaoViewModel,
    preferences: ReaderPreferences,
    billing: BillingState,
    speech: SpeechState,
    modifier: Modifier = Modifier,
) {
    val activity = LocalActivity.current
    val uriHandler = LocalUriHandler.current
    var versionTapCount by rememberSaveable { mutableIntStateOf(0) }
    var showReviewAccess by rememberSaveable { mutableStateOf(false) }
    var reviewAccessCode by rememberSaveable { mutableStateOf("") }
    var reviewAccessError by remember { mutableStateOf(false) }

    if (showReviewAccess) {
        AlertDialog(
            onDismissRequest = { showReviewAccess = false },
            title = { Text(stringResource(R.string.reviewer_access_title)) },
            text = {
                Column {
                    OutlinedTextField(
                        value = reviewAccessCode,
                        onValueChange = {
                            reviewAccessCode = it
                            reviewAccessError = false
                        },
                        label = { Text(stringResource(R.string.reviewer_access_code)) },
                        isError = reviewAccessError,
                        singleLine = true,
                    )
                    if (reviewAccessError) {
                        Text(
                            stringResource(R.string.reviewer_access_invalid),
                            color = MaterialTheme.colorScheme.error,
                        )
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    if (model.enableReviewAccess(reviewAccessCode)) {
                        showReviewAccess = false
                        reviewAccessCode = ""
                    } else {
                        reviewAccessError = true
                    }
                }) { Text(stringResource(R.string.reviewer_access_unlock)) }
            },
            dismissButton = {
                TextButton(onClick = { showReviewAccess = false }) {
                    Text(stringResource(R.string.reviewer_access_cancel))
                }
            },
        )
    }

    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 22.dp, vertical = 24.dp),
        verticalArrangement = Arrangement.spacedBy(18.dp),
    ) {
        item {
            Text(stringResource(R.string.settings), style = MaterialTheme.typography.headlineLarge, fontFamily = FontFamily.Serif)
        }
        item {
            SettingsCard(stringResource(R.string.appearance)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    AppTheme.entries.forEach { theme ->
                        val isSelected = theme == preferences.theme
                        val selectionModifier = Modifier.semantics { selected = isSelected }
                        if (isSelected) {
                            Button(
                                onClick = { model.setTheme(theme) },
                                modifier = selectionModifier,
                            ) { Text(theme.localizedName()) }
                        } else {
                            OutlinedButton(
                                onClick = { model.setTheme(theme) },
                                modifier = selectionModifier,
                            ) { Text(theme.localizedName()) }
                        }
                    }
                }
                Spacer(Modifier.height(14.dp))
                Text(stringResource(R.string.text_size_percent, preferences.fontScale * 100))
                val textSizeControlLabel = stringResource(R.string.text_size_control)
                Slider(
                    value = preferences.fontScale.toFloat(),
                    onValueChange = { model.setFontScale(it.toDouble()) },
                    valueRange = 0.85f..1.30f,
                    steps = 2,
                    modifier = Modifier.semantics {
                        contentDescription = textSizeControlLabel
                    },
                )
            }
        }
        item {
            SettingsCard(stringResource(R.string.reading_voice)) {
                Text(stringResource(R.string.american_english_default), color = MaterialTheme.colorScheme.onSurfaceVariant)
                if (!speech.modelDownload.ready) {
                    Spacer(Modifier.height(12.dp))
                    ModelDownloadStatus(
                        state = speech.modelDownload,
                        onRetry = model::retryModelDownload,
                    )
                }
                if (speech.phase == SpeechPhase.Error) {
                    speech.error?.let { error ->
                        Spacer(Modifier.height(12.dp))
                        Text(error, color = MaterialTheme.colorScheme.error)
                    }
                }
                Spacer(Modifier.height(12.dp))
                Text(stringResource(R.string.speech_speed, preferences.speechRate))
                val speechSpeedControlLabel = stringResource(R.string.speech_speed_control)
                Slider(
                    value = preferences.speechRate.toFloat(),
                    onValueChange = { model.setSpeechRate(it.toDouble()) },
                    valueRange = 0.75f..1.35f,
                    steps = 5,
                    modifier = Modifier.semantics {
                        contentDescription = speechSpeedControlLabel
                    },
                )
            }
        }
        items(speech.voices, key = { it.id }) { voice ->
            val previewSample = stringResource(R.string.voice_preview_sample)
            val isSelected = voice.id == speech.selectedVoiceId
            Row(
                Modifier
                    .fillMaxWidth()
                    .selectable(
                        selected = isSelected,
                        role = Role.RadioButton,
                        onClick = {
                            model.selectVoice(
                                voice.id,
                                preferences.speechRate,
                                previewSample,
                            )
                        },
                    )
                    .padding(vertical = 8.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Column(Modifier.weight(1f)) {
                    Text(voice.label, style = MaterialTheme.typography.titleSmall)
                    Text(voice.locale, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                if (isSelected) Icon(Icons.Filled.Check, contentDescription = stringResource(R.string.voice_selected))
            }
        }
        item {
            SettingsCard(stringResource(R.string.full_book)) {
                if (billing.unlocked) {
                    Text(stringResource(R.string.full_access_unlocked), color = MaterialTheme.colorScheme.primary)
                } else {
                    Text(stringResource(R.string.settings_purchase_description))
                    Spacer(Modifier.height(12.dp))
                    Button(
                        onClick = { activity?.let(model::purchase) },
                        enabled = activity != null && billing.canPurchase,
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(stringResource(R.string.unlock_full_book_price, billing.price))
                    }
                }
                OutlinedButton(onClick = model::restorePurchases, modifier = Modifier.fillMaxWidth()) {
                    Text(stringResource(R.string.restore_purchases))
                }
                if (!billing.connected && !billing.loading && billing.message == null) {
                    Text(
                        stringResource(R.string.billing_connect_to_play),
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                billing.message?.let {
                    Text(
                        it,
                        color = if (billing.messageIsError) {
                            MaterialTheme.colorScheme.error
                        } else {
                            MaterialTheme.colorScheme.onSurfaceVariant
                        },
                    )
                }
            }
        }
        item {
            SettingsCard(stringResource(R.string.about_and_support)) {
                OutlinedButton(
                    onClick = { uriHandler.openUri(PrivacyPolicyUrl) },
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(stringResource(R.string.privacy_policy))
                }
                OutlinedButton(
                    onClick = { uriHandler.openUri(SupportUrl) },
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(stringResource(R.string.support))
                }
                Text(
                    stringResource(R.string.app_version, BuildConfig.VERSION_NAME),
                    modifier = Modifier.clickable {
                        versionTapCount += 1
                        if (versionTapCount >= 7) {
                            versionTapCount = 0
                            reviewAccessError = false
                            showReviewAccess = true
                        }
                    },
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
        item {
            Text(
                pluralStringResource(
                    R.plurals.content_summary,
                    model.chapters.size,
                    model.edition.locale,
                    model.chapters.size,
                ),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

private const val PrivacyPolicyUrl = "https://rockhammerlabs.com/daodejing/privacy"
private const val SupportUrl = "https://rockhammerlabs.com/daodejing/support"

@Composable
private fun AppTheme.localizedName(): String = stringResource(
    when (this) {
        AppTheme.System -> R.string.theme_system
        AppTheme.Light -> R.string.theme_light
        AppTheme.Dark -> R.string.theme_dark
    },
)

@Composable
private fun SettingsCard(title: String, content: @Composable ColumnScope.() -> Unit) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)) {
        Column(Modifier.fillMaxWidth().padding(18.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium, fontFamily = FontFamily.Serif)
            Spacer(Modifier.height(8.dp))
            content()
        }
    }
}
