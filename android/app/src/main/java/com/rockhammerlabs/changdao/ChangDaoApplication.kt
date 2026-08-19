package com.rockhammerlabs.changdao

import android.app.Application
import androidx.lifecycle.DefaultLifecycleObserver
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.ProcessLifecycleOwner
import com.rockhammerlabs.changdao.content.AssetContentRepository
import com.rockhammerlabs.changdao.content.ContentRepository
import com.rockhammerlabs.changdao.platform.BillingRepository
import com.rockhammerlabs.changdao.platform.EntitlementRepository
import com.rockhammerlabs.changdao.platform.MeloSpeechController
import com.rockhammerlabs.changdao.platform.ProcessExitDiagnostics
import com.rockhammerlabs.changdao.platform.ReaderPreferencesRepository
import com.rockhammerlabs.changdao.platform.RemoteModelManager
import com.rockhammerlabs.changdao.platform.RemoteModelRuntime
import com.rockhammerlabs.changdao.platform.SpeechController

class ChangDaoApplication : Application() {
    val container: AppContainer by lazy { AppContainer(this) }

    override fun onCreate() {
        super.onCreate()
        ProcessExitDiagnostics.recordNewExits(this)
        val appContainer = container
        appContainer.models.ensureDownload()
        ProcessLifecycleOwner.get().lifecycle.addObserver(
            object : DefaultLifecycleObserver {
                override fun onStart(owner: LifecycleOwner) {
                    appContainer.speech.setPlaybackForeground(true)
                }

                override fun onStop(owner: LifecycleOwner) {
                    appContainer.speech.setPlaybackForeground(false)
                }
            },
        )
    }
}

class AppContainer(application: Application) {
    val content: ContentRepository = AssetContentRepository(application.assets, locale = "en-US")
    val preferences = ReaderPreferencesRepository(application)
    val entitlements = EntitlementRepository(application)
    val models: RemoteModelManager = RemoteModelRuntime.manager(application)
    val speech: SpeechController = MeloSpeechController(application, models)
    val billing = BillingRepository(application, entitlements)
}
