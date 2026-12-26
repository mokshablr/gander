package com.arjun.gander

import android.content.Context
import android.content.Intent
import android.os.Looper
import android.webkit.WebMessage
import android.webkit.WebView
import android.widget.FrameLayout
import androidx.core.view.children
import androidx.test.core.app.ApplicationProvider
import java.time.Duration
import java.util.concurrent.Executor
import org.robolectric.Shadows.shadowOf
import org.robolectric.android.controller.ActivityController

/**
 * The viewer for [fixture], from another app, with what it asks of the provider asked inline, so
 * its page is loading by the time this returns.
 */
internal fun ClosesActivities.openViewer(fixture: String): ActivityController<ViewerActivity> {
    val context = ApplicationProvider.getApplicationContext<Context>()
    val uri = FixtureProvider.uriFor(fixture)
    val intent = Intent(context, ViewerActivity::class.java)
        .setAction(Intent.ACTION_VIEW)
        .setDataAndType(uri, context.contentResolver.getType(uri))
    val controller = build(ViewerActivity::class.java, intent)
    controller.get().documentLoader = Executor { it.run() }
    return controller.setup().also { settle() }
}

/** Runs what the main thread has to do in the next second, animations included. */
internal fun settle() = shadowOf(Looper.getMainLooper()).idleFor(Duration.ofSeconds(1))

internal val ViewerActivity.web
    get() = findViewById<FrameLayout>(R.id.container).children.filterIsInstance<WebView>().single()

/** The page finishing its load, when the viewer hands it the channel. */
internal fun ViewerActivity.pageLoads() = web.webViewClient.onPageFinished(web, shadowOf(web).lastLoadedUrl)

/** Something the page says up the channel, heard as the app hears it. */
internal fun ViewerActivity.pageSays(vararg messages: String) {
    val mine = shadowOf(web).createdPorts.single()[0]
    messages.forEach { mine.webMessageCallback.onMessage(mine, WebMessage(it)) }
    settle()
}

/** Everything the app has said down the channel so far. */
internal fun ViewerActivity.said(): List<String> = shadowOf(web).createdPorts.single()[0].outgoingMessages
