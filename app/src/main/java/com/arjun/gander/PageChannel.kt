package com.arjun.gander

import android.annotation.SuppressLint
import android.os.Handler
import android.os.Looper
import android.webkit.WebView
import androidx.core.net.toUri
import androidx.webkit.WebMessageCompat
import androidx.webkit.WebMessagePortCompat
import androidx.webkit.WebViewCompat

/**
 * Gander's end of the one message channel into the page on show.
 *
 * The only channel from this app into a page, and deliberately not addJavascriptInterface:
 * PortMessage.kt says why. What comes back is read as a few integers or one of a few fixed
 * words, and dropped if it is anything else: see [parsePortMessage]. The note beside
 * vwAskPassword in app.js says why that boundary is most of what keeps a document away from
 * the app.
 *
 * Down it go the commands in [PortCommand]: a search, night mode, Go to page, a Contents
 * entry, Back's "close what is over the document", and the room the title bar leaves.
 */
internal class PageChannel {

    private var port: WebMessagePortCompat? = null

    /** Whether the page has been handed its end. */
    val isOpen: Boolean get() = port != null

    /**
     * Hands the page its end of a new channel, and answers whether it did: not when one is
     * already open. Each message the page sends is handed to
     * [heard] parsed, or as null when it is not one the renderer sends.
     *
     * Posted on page finished rather than at load, because the listener that takes it
     * lives in the page and is not there until the page has run.
     */
    @SuppressLint("RequiresFeature") // Every phone Gander runs on has message channels: they came with Android 6
    fun open(web: WebView, heard: (PortMessage?) -> Unit): Boolean {
        if (port != null) return false
        val ends = WebViewCompat.createWebMessageChannel(web)
        val mine = ends[0]
        mine.setWebMessageCallback(
            Handler(Looper.getMainLooper()),
            object : WebMessagePortCompat.WebMessageCallbackCompat() {
                override fun onMessage(port: WebMessagePortCompat, message: WebMessageCompat?) {
                    heard(parsePortMessage(message?.data))
                }
            })
        port = mine
        // Addressed to Gander's own origin rather than to "*", so the port is only ever
        // handed to a page served from it, whatever the WebView is showing by then.
        WebViewCompat.postWebMessage(web, WebMessageCompat("vw-search-port", arrayOf(ends[1])), "https://$ASSET_HOST".toUri())
        return true
    }

    /** Sends [command] down the channel, once the page has one. */
    @SuppressLint("RequiresFeature") // As in open()
    fun tell(command: String) {
        port?.postMessage(WebMessageCompat(command))
    }

    @SuppressLint("RequiresFeature") // As in open()
    fun close() {
        runCatching { port?.close() }
        port = null
    }

    companion object {
        /**
         * Whether the page for [kind] is handed the channel: a page that searches itself, and a
         * paged or night-mode document whatever searches it, since its page counter and night
         * mode go over the channel too, as does where in any other document the reader is.
         */
        fun handedTo(kind: FileKind, searchesItself: Boolean): Boolean =
            searchesItself || kind.paged || kind.turnsOver || kind.keepsSpot
    }
}
