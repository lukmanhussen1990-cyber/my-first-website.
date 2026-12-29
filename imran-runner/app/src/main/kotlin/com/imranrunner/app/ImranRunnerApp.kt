package com.imranrunner.app

import android.app.Application
import com.imranrunner.app.di.AppContainer
import com.imranrunner.app.notify.Notifications
import com.imranrunner.app.notify.Schedules
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch

class ImranRunnerApp : Application() {
    val container by lazy { AppContainer(this) }

    override fun onCreate() {
        super.onCreate()
        Notifications.createChannels(this)
        container.scope.launch {
            container.settings.settings.map { it.notifications }.distinctUntilChanged().collect { Schedules.apply(this@ImranRunnerApp, it) }
        }
    }
}
