package com.arjun.gander

import android.content.Context
import android.view.inputmethod.InputMethodManager
import android.webkit.WebView
import android.widget.EditText
import android.widget.ImageButton
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.appbar.MaterialToolbar

/**
 * Where a search goes. Two of these, because native find cannot see a whole document.
 *
 * findAllAsync is Chromium's own find-in-page, which searches the DOM. pdf.html holds
 * only about eleven pages of a document in the DOM at once, so native find would
 * report matches from the part of it currently on screen and silently miss the rest,
 * which is worse than offering no search at all. PDF therefore searches in the page,
 * over text it extracts itself, and reports back over a message port. So do the Word,
 * prose, Markdown, text, spreadsheet and slide pages, through find.js, for the same
 * reason on a smaller scale: a workbook draws one sheet at a time and a long text file
 * its first pages. Native find is what those fall back to on an engine too old to mark
 * matches for them, see [searchesInPage], and what everything else is searched with.
 */
private interface Finder {
    fun query(q: String)
    fun next()
    fun prev()
    fun clear()
}

/** [moved] tells the page a hit is about to move it, as the page hears nothing of native find. */
private class NativeFinder(private val web: WebView, private val moved: () -> Unit) : Finder {
    override fun query(q: String) {
        moved()
        web.findAllAsync(q)
    }
    override fun next() {
        moved()
        web.findNext(true)
    }
    override fun prev() {
        moved()
        web.findNext(false)
    }
    override fun clear() = web.clearMatches()
}

/**
 * Search in the page on show: the bar under the title bar, its count, and where a search goes.
 * The viewer hands it the [channel] and the WebView, and is told when the bar [opened] and
 * [closed], for the parts that stand down for it.
 */
internal class InPageSearch(
    private val activity: AppCompatActivity,
    private val channel: PageChannel,
    private val webView: () -> WebView?,
    private val opened: () -> Unit,
    private val closed: () -> Unit,
) {

    /**
     * True while the find box is up. The page readout stands down for it: two counters
     * on one screen, the lower of them behind the keyboard, is not information.
     */
    var isOpen = false
        private set

    /** Set once the counter exists, called with (position, total, indexFinished). */
    private var onSearchCount: ((Int, Int, Boolean) -> Unit)? = null

    /**
     * Closes the search bar, whoever asked: the close button, Back, or a renderer that
     * died underneath it. Held as a field because the viewer reaches it from outside setUp,
     * through close(), and it stays a no-op until there is a bar to close.
     */
    private var closeSearchBar: () -> Unit = {}

    /**
     * Takes Back while the search bar is open, so it closes the bar instead of the
     * document, which would throw away the reading position and the query together.
     *
     * Nothing here calls finish(). The callback closes the bar and switches itself off,
     * and the next press falls through to the default, which is what keeps predictive
     * back working: an enabled callback suppresses the animation and owns the event.
     */
    val backCallback = object : OnBackPressedCallback(false) {
        override fun handleOnBackPressed() = closeSearchBar()
    }

    /** Closes the bar, if it is open. */
    fun close() = closeSearchBar()

    /** A count the page sent over the channel. */
    fun counted(active: Int, total: Int, settled: Boolean) {
        onSearchCount?.invoke(active, total, settled)
    }

    /** The channel has gone, and its counts with it. */
    fun forgetCount() {
        onSearchCount = null
    }

    /**
     * Sets search up for a page of [kind]: over the channel where the page searches itself, as
     * [pageSearches] says, and with findAllAsync otherwise. Nothing to search where [blocked],
     * the page being the card saying the WebView is too old.
     */
    fun setUp(toolbar: MaterialToolbar, kind: FileKind, pageSearches: Boolean, blocked: Boolean) {
        val bar = activity.findViewById<LinearLayout>(R.id.searchBar)
        val input = activity.findViewById<EditText>(R.id.searchInput)
        val count = activity.findViewById<TextView>(R.id.searchCount)
        val searchItem = toolbar.menu.findItem(R.id.action_search)

        val web = webView()
        // A 3D model is a picture drawn on a canvas, and the only words on its page are its
        // size, so there is nothing in it to find. A CAD drawing's words are drawn on its canvas
        // too, where find does not look. Nor in a PDF's simple view, which shows pictures of its
        // pages, or in a GIF, AVIF, ICO or SVG: even an SVG's text is inside an <img>, where the
        // WebView's find does not look.
        val wordless = kind == FileKind.MODEL || kind == FileKind.DRAWING || kind == FileKind.PDF_SIMPLE ||
            kind == FileKind.IMAGE_WEB
        if (web == null || (kind == FileKind.PDF && !PageChannel.supported()) || blocked || wordless) {
            // No WebView at all, or one too old to carry a message channel, which is close to
            // unreachable since channels came long before the Chromium 125 pdf.html needs. Or a
            // PDF, Word or Markdown file under the card saying the WebView is too old, which has
            // no document on it to search.
            searchItem.isVisible = false
            return
        }
        // Not on the card for a format Gander doesn't know, which has only its own words to find,
        // until its View as text has put the file there: see onPageFinished.
        searchItem.isVisible = kind != FileKind.UNSUPPORTED

        // One place that renders a count, whichever transport produced it. The
        // ordering inside it is load-bearing and is explained where it happens.
        val show = { active: Int, total: Int, settled: Boolean ->
            val asked = input.text.isNotEmpty()
            // Set the spoken form before the text: the live region fires on the text
            // change, and by then the description has to be the one to read out
            count.contentDescription = when {
                total > 0 -> activity.getString(R.string.match_count_spoken, active, total)
                // "No matches" only once there is nothing left to look through. While
                // the PDF index is still being read a zero is a not-yet, and saying so
                // out loud would be wrong twice over: wrong now, and again when the
                // count changes under the reader.
                asked && settled -> activity.getString(R.string.no_matches)
                else -> null
            }
            count.text = when {
                total > 0 -> activity.getString(R.string.match_count, active, total)
                asked && settled -> activity.getString(R.string.match_count, 0, 0)
                else -> ""
            }
        }

        val finder: Finder
        if (pageSearches) {
            onSearchCount = { active, total, settled -> show(active, total, settled) }
            finder = PortFinder()
        } else {
            web.setFindListener { active, total, done ->
                // Native find counts from zero and only means it once done.
                if (done) show(active + 1, total, true)
            }
            finder = NativeFinder(web) { channel.tell(PortCommand.moved()) }
        }

        // Every call into the finder goes through here. NativeFinder holds the WebView
        // directly, and onRenderProcessGone destroys it and nulls the field before
        // showRendererGone runs, so a clear arriving after that would land on a dead
        // one. The close path reaches this twice over: once itself, and once through the
        // text watcher that emptying the box fires.
        fun find(action: (Finder) -> Unit) { if (webView() != null) action(finder) }

        val imm = activity.getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        searchItem.setOnMenuItemClickListener {
            bar.visibility = LinearLayout.VISIBLE
            backCallback.isEnabled = true
            isOpen = true
            opened()
            input.requestFocus()
            imm.showSoftInput(input, InputMethodManager.SHOW_IMPLICIT)
            true
        }
        input.addTextChangedListener(object : android.text.TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
            override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
            override fun afterTextChanged(s: android.text.Editable?) {
                val q = s?.toString().orEmpty()
                if (q.isEmpty()) {
                    find { it.clear() }
                    count.text = ""
                    count.contentDescription = null
                } else {
                    find { it.query(q) }
                }
            }
        })
        input.setOnEditorActionListener { _, _, _ ->
            find { it.next() }
            true
        }
        activity.findViewById<ImageButton>(R.id.searchPrev).setOnClickListener { find { it.prev() } }
        activity.findViewById<ImageButton>(R.id.searchNext).setOnClickListener { find { it.next() } }

        closeSearchBar = {
            imm.hideSoftInputFromWindow(input.windowToken, 0)
            input.text.clear()
            find { it.clear() }
            bar.visibility = LinearLayout.GONE
            backCallback.isEnabled = false
            isOpen = false
            closed()
        }
        activity.findViewById<ImageButton>(R.id.searchClose).setOnClickListener { closeSearchBar() }
    }

    /**
     * What the reader last asked for, kept so it can be asked again.
     *
     * The search button is on the toolbar from the moment the activity is built, but
     * the channel does not exist until the page has run. Somebody quick enough to open
     * the box and type in that window would otherwise have their query go nowhere,
     * with the counter sitting empty and no way back except retyping it.
     */
    var pendingQuery: String = ""
        private set

    /** One letter of command, then the payload. Read by onCommand() in pdf.mjs and find.js. */
    private inner class PortFinder : Finder {
        override fun query(q: String) {
            pendingQuery = q
            channel.tell(PortCommand.query(q))
        }
        override fun next() = channel.tell(PortCommand.next())
        override fun prev() = channel.tell(PortCommand.prev())
        override fun clear() {
            pendingQuery = ""
            channel.tell(PortCommand.clear())
        }
    }
}
