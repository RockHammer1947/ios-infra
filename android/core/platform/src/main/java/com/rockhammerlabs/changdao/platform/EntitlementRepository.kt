package com.rockhammerlabs.changdao.platform

import android.content.Context
import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.io.File

/**
 * Keeps the last Play-verified entitlement available while the device is offline.
 *
 * The file lives in no-backup storage so an entitlement cannot be restored to
 * another device by Android cloud backup or device transfer.
 */
class EntitlementRepository(context: Context) {
    private val appContext = context.applicationContext
    private val store = PreferenceDataStoreFactory.create(
        scope = CoroutineScope(SupervisorJob() + Dispatchers.IO),
        produceFile = {
            File(appContext.noBackupFilesDir, "billing_entitlement.preferences_pb")
        },
    )

    val cachedFullAccess: Flow<Boolean> = store.data.map { values ->
        values[Keys.CachedFullAccess] ?: false
    }

    suspend fun cacheFullAccess(unlocked: Boolean) {
        store.edit { it[Keys.CachedFullAccess] = unlocked }
    }

    private object Keys {
        val CachedFullAccess = booleanPreferencesKey("full_access_cached")
    }
}
