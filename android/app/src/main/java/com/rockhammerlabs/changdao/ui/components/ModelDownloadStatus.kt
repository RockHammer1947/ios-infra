package com.rockhammerlabs.changdao.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.rockhammerlabs.changdao.R
import com.rockhammerlabs.changdao.platform.ModelDownloadPhase
import com.rockhammerlabs.changdao.platform.ModelDownloadState
import kotlin.math.ceil

@Composable
fun ModelDownloadStatus(
    state: ModelDownloadState,
    onRetry: () -> Unit,
    modifier: Modifier = Modifier,
) {
    if (state.ready) return
    val retryable = state.phase == ModelDownloadPhase.Failed ||
        state.phase == ModelDownloadPhase.InsufficientStorage
    Column(modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        if (state.phase == ModelDownloadPhase.Verifying || state.totalBytes <= 0L) {
            LinearProgressIndicator(Modifier.fillMaxWidth())
        } else {
            LinearProgressIndicator(progress = { state.progress }, modifier = Modifier.fillMaxWidth())
        }
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = modelDownloadLabel(state),
                style = MaterialTheme.typography.bodySmall,
                color = if (retryable) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.weight(1f),
            )
            if (retryable) {
                TextButton(onClick = onRetry) {
                    Text(stringResource(R.string.retry))
                }
            }
        }
        if (!retryable) {
            Text(
                stringResource(R.string.voice_model_keep_reading),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun modelDownloadLabel(state: ModelDownloadState): String = when (state.phase) {
    ModelDownloadPhase.WaitingForNetwork -> stringResource(R.string.voice_model_waiting_network)
    ModelDownloadPhase.Verifying -> stringResource(R.string.voice_model_verifying)
    ModelDownloadPhase.InsufficientStorage -> {
        val required = state.requiredStorageBytes ?: 0L
        val available = state.availableStorageBytes ?: 0L
        val missingMiB = ceil((required - available).coerceAtLeast(0L) / MIB.toDouble()).toInt().coerceAtLeast(1)
        stringResource(R.string.voice_model_insufficient_storage, missingMiB)
    }
    ModelDownloadPhase.Failed -> stringResource(R.string.voice_model_failed)
    else -> stringResource(R.string.voice_model_downloading, (state.progress * 100).toInt())
}

private const val MIB = 1024L * 1024L
