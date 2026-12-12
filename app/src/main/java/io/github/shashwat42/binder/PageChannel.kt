package io.github.shashwat42.binder

import android.annotation.SuppressLint
import android.os.Handler
import android.os.Looper
import android.webkit.WebView
import androidx.core.net.toUri
import androidx.webkit.WebMessageCompat
import androidx.webkit.WebMessagePortCompat
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature

/**
 * Binder's end of the one message channel into the page on show.
 *
 * This is the only channel from this app into a page, and it is deliberately not
 * addJavascriptInterface. That call reflects a Java object into script running on
 * an untrusted document and lets it call methods on it; this passes strings, in
 * the same direction the query parameters on the URL already go. Nothing on
 * either side is evaluated, and what comes back is read as a few integers or one of a
 * few fixed words, and dropped if it is anything else: see [parsePortMessage]. See the note
 * beside vwAskPassword in pdf.mjs about why that boundary is most of what keeps a document
 * away from the app.
 *
 * Down it go the commands in [PortCommand]: a search, night mode, Go to page, a Contents
 * entry, Back's "close what is over the document", and the room the title bar leaves.
 */
internal class PageChannel {

    private var port: WebMessagePortCompat? = null

    /** Whether the page has been handed its end. */
    val isOpen: Boolean get() = port != null

    /**
     * Hands the page its end of a new channel, and answers whether it did: not where the
     * WebView can't, nor when one is already open. Each message the page sends is handed to
     * [heard] parsed, or as null when it is not one the renderer sends.
     *
     * Posted on page finished rather than at load, because the listener that takes it
     * lives in the page and is not there until the page has run.
     */
    @SuppressLint("RequiresFeature") // Checked by supported() on the first line, which lint can't follow
    fun open(web: WebView, heard: (PortMessage?) -> Unit): Boolean {
        if (!supported() || port != null) return false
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
        // Addressed to Binder's own origin rather than to "*", so the port is only ever
        // handed to a page served from it, whatever the WebView is showing by then.
        WebViewCompat.postWebMessage(web, WebMessageCompat("vw-search-port", arrayOf(ends[1])), "https://$ASSET_HOST".toUri())
        return true
    }

    /** Sends [command] down the channel, once the page has one. */
    @SuppressLint("RequiresFeature") // A channel exists only where supported() found the feature
    fun tell(command: String) {
        port?.postMessage(WebMessageCompat(command))
    }

    @SuppressLint("RequiresFeature") // A channel exists only where supported() found the feature
    fun close() {
        runCatching { port?.close() }
        port = null
    }

    companion object {
        fun supported(): Boolean =
            WebViewFeature.isFeatureSupported(WebViewFeature.CREATE_WEB_MESSAGE_CHANNEL) &&
                WebViewFeature.isFeatureSupported(WebViewFeature.POST_WEB_MESSAGE) &&
                WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_PORT_SET_MESSAGE_CALLBACK) &&
                WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_PORT_POST_MESSAGE) &&
                WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_PORT_CLOSE)

        /**
         * Whether the page for [kind] is handed the channel: a page that searches itself, and a
         * paged or night-mode document whatever searches it, since its page counter and night
         * mode go over the channel too, as does where in any other document the reader is.
         */
        fun handedTo(kind: FileKind, searchesItself: Boolean): Boolean =
            searchesItself || ((kind.paged || kind.turnsOver || kind.keepsSpot) && supported())
    }
}
