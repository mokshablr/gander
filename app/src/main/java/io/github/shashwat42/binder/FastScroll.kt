package io.github.shashwat42.binder

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.graphics.Rect
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.ViewGroup
import android.webkit.WebView
import androidx.core.view.ViewCompat

/**
 * A WebView that will say how far down it is.
 *
 * The three measurements are protected on View, and widening them is the only reason
 * this class exists. Reading the scroll here rather than asking the page is what lets
 * one thumb serve every viewer, including the six that have no channel back to the
 * app at all. It is also why the thumb is a native view and not drawn in the page:
 * pdf.html has no viewport meta and is zoomed to fit from a fixed 980 CSS px layout,
 * so a position: fixed scrubber would be pinned to a viewport the reader is not
 * looking at and would slide off screen the moment they pinched in.
 */
internal class ScrollProbeWebView(context: Context) : WebView(context), ZoomSurface {
    fun verticalOffset(): Int = computeVerticalScrollOffset()
    fun verticalRange(): Int = computeVerticalScrollRange()
    fun verticalExtent(): Int = computeVerticalScrollExtent()

    // What a double tap reads; zoomBy and scrollTo are the WebView's own. See DoubleTapZoom.
    override fun viewWidth(): Int = width
    override fun viewHeight(): Int = height
    override fun scrolledX(): Int = scrollX
    override fun scrolledY(): Int = scrollY
    override fun rangeX(): Int = computeHorizontalScrollRange()
    override fun rangeY(): Int = computeVerticalScrollRange()
}

/**
 * The scroll thumb beside a WebView page: a native view, so one thumb serves every viewer.
 * The viewer hands it the WebView, and is told when a finger takes and lets go of the thumb
 * and how far down a drag has it, for the readout.
 */
internal class FastScroll(
    private val activity: Activity,
    private val webView: () -> ScrollProbeWebView?,
    private val grabbed: () -> Unit,
    private val released: (MotionEvent) -> Unit,
    private val dragReadout: (Float) -> Unit,
) {

    private val track: View by lazy { activity.findViewById(R.id.fastScrollTrack) }
    private val thumb: View by lazy { activity.findViewById(R.id.fastScrollThumb) }

    /**
     * The track goes up and down with the thumb, so the strip stops standing between a
     * reader and the document the moment there is nothing to grab. The exclusion rect is
     * refreshed once it has settled, because where the thumb ends up is what the back
     * gesture has to be kept off.
     */
    private val thumbFader by lazy {
        AutoHide(
            view = thumb,
            hidden = View.INVISIBLE,
            companion = track,
            canFade = { !dragging },
            onSettled = { excludeThumbFromBackGesture() },
        )
    }

    /** Whether there is enough document to be worth scrubbing. Sticky; see sync. */
    private var thumbShown = false

    /**
     * Whether this document gets a thumb at all.
     *
     * The scroll listener runs for every WebView, so the one format setUp turns
     * down has to be turned down here too, or its scrolls would put a thumb up anyway.
     */
    private var enabled = false

    /** The rect last handed to the window manager; see excludeThumbFromBackGesture. */
    private var excludedRect: Rect? = null

    /** Whether a finger has hold of the thumb. */
    var dragging = false
        private set
    private var grabOffset = 0f
    private var pendingScrollY = 0
    private var scrollQueued = false

    /**
     * Wires the thumb to a WebView, for every format but one.
     *
     * A photo is the document this is wrong for. Fitted to the screen it cannot scroll at
     * all, so the gate in sync would keep the thumb away by itself; pinched to
     * three times it can, because the scroll range grows with the zoom while the screen
     * does not, and the gate then opens and puts a vertical scrubber over an image
     * somebody is panning in two directions.
     *
     * Nothing else is excluded by kind, and UNSUPPORTED in particular must not be: its
     * "View as text" button replaces the card with text.html inside this same WebView
     * while the kind here stays UNSUPPORTED, and the file it does that for is exactly the
     * multi-megabyte one worth scrubbing. Geometry already hides the thumb on the card,
     * which is a screenful, and brings it back on the text, which is not.
     */
    @SuppressLint("ClickableViewAccessibility")
    fun setUp(web: ScrollProbeWebView, kind: FileKind) {
        enabled = false
        hideNow()
        if (kind == FileKind.IMAGE_WEB) return
        enabled = true
        // Binder's thumb replaces the WebView's own bar rather than sitting beside it.
        // This is the View's scrollbar and not a web one, so no stylesheet reaches it;
        // it stays on for a photo, where the thumb deliberately does not appear and that
        // bar is then the only position feedback there is.
        web.isVerticalScrollBarEnabled = false

        // Rotation does not rebuild this activity, so there is no onCreate to measure
        // from again; a layout change is the only word we get that the screen turned.
        web.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> sync() }
        // And the track's own, which starts lower when the title bar floats over the document
        track.addOnLayoutChangeListener { _, _, t, _, b, _, oldT, _, oldB ->
            if (b - t != oldB - oldT) sync()
        }

        track.setOnTouchListener { _, event ->
            val probe = webView()
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    val top = thumb.translationY
                    val slop = ViewConfiguration.get(activity).scaledTouchSlop
                    val onThumb = thumbShown &&
                        event.y >= top - slop && event.y <= top + thumb.height + slop
                    if (probe == null || !onThumb) {
                        // Handed back, so the parent carries on down its child list to
                        // the document. Without this the 48dp strip would swallow every
                        // scroll made with a right thumb.
                        false
                    } else {
                        dragging = true
                        // A drag down the thumb is the reader scrolling, and moves the title bar
                        grabbed()
                        grabOffset = event.y - top
                        thumb.isPressed = true
                        track.parent.requestDisallowInterceptTouchEvent(true)
                        // Nothing else can stop a fling that is already running. This
                        // overlay is a sibling of the WebView, so the touch never reaches
                        // it and never aborts its scroller, and the fling would then
                        // fight every scrollTo below.
                        probe.flingScroll(0, 0)
                        thumbFader.cancelIdle()
                        dragTo(probe, event.y)
                        true
                    }
                }
                MotionEvent.ACTION_MOVE -> {
                    // The field, every time. onRenderProcessGone destroys the WebView and
                    // nulls it, and a drag under way would otherwise still be talking to
                    // one that has gone.
                    if (dragging && probe != null) { dragTo(probe, event.y); true } else false
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    if (!dragging) false else {
                        dragging = false
                        thumb.isPressed = false
                        // Where the finger left it is where the back gesture has to be
                        // kept off; dragTo does not pay for this on every move.
                        excludeThumbFromBackGesture()
                        released(event)
                        thumbFader.restartIdle()
                        true
                    }
                }
                else -> false
            }
        }
        sync()
    }

    /** Where the thumb belongs, and whether it belongs on screen at all. */
    fun sync() {
        if (!enabled) return
        val web = webView() ?: return
        val range = web.verticalRange()
        val extent = web.verticalExtent()
        if (extent <= 0) return

        thumbShown = thumbShown(range, extent, thumbShown)
        if (!thumbShown) {
            hideNow()
            return
        }

        val trackHeight = track.height
        if (trackHeight <= 0) return
        // One height whatever the document's length or zoom, so the strip of edge the thumb
        // keeps from the back gesture is always this small.
        val height = activity.resources.getDimensionPixelSize(R.dimen.fast_scroll_thumb_height)
            .coerceAtMost(trackHeight)
        if (thumb.layoutParams.height != height) {
            thumb.layoutParams = thumb.layoutParams.also { it.height = height }
        }
        if (!dragging) {
            thumb.translationY =
                thumbOffset(trackHeight, height, web.verticalOffset(), range, extent)
        }
        show()
        excludeThumbFromBackGesture()
    }

    private fun dragTo(web: ScrollProbeWebView, y: Float) {
        val travel = (track.height - thumb.height).toFloat()
        if (travel <= 0f) return
        val at = (y - grabOffset).coerceIn(0f, travel)
        thumb.translationY = at
        dragTarget(at, travel, web.verticalRange(), web.verticalExtent())?.let(::queueScroll)
        dragReadout(at / travel)
    }

    /**
     * One scroll per frame however many touch events arrive in it. A drag can deliver
     * events faster than the screen refreshes, and every scrollTo is a hop into the
     * renderer process.
     *
     * The horizontal offset is carried through rather than zeroed. The pages with no viewport
     * meta lay out at 980 CSS px, and a spreadsheet or a slide is routinely wider than the screen
     * even unzoomed, so scrolling to x = 0 would snap the reader back to the left edge on every move.
     */
    private fun queueScroll(y: Int) {
        pendingScrollY = y
        if (scrollQueued) return
        scrollQueued = true
        track.postOnAnimation {
            scrollQueued = false
            val web = webView() ?: return@postOnAnimation
            web.scrollTo(web.scrollX, pendingScrollY)
        }
    }

    private fun show() {
        thumbFader.show()
        if (!dragging) thumbFader.restartIdle()
    }

    /** Off, and the drag off with it: for a document too short to be worth scrubbing. */
    private fun hideNow() {
        dragging = false
        thumb.isPressed = false
        thumbFader.hideNow()
    }

    /**
     * Keeps the back gesture off the thumb.
     *
     * On gesture navigation the edge the thumb sits on is the back swipe, and without
     * this the thumb is a control you cannot touch. A no-op below API 29, and one thumb
     * is nowhere near the 200dp per edge the system allows.
     */
    private fun excludeThumbFromBackGesture() {
        val want =
            if (thumb.visibility != View.VISIBLE) null
            else thumb.translationY.toInt().let { Rect(0, it, track.width, it + thumb.height) }
        // Only when it has actually moved. This is reached from the scroll listener, so
        // it runs once a frame for the length of every fling, and each call that gets
        // through allocates a Rect and a list and then reports the change to the window
        // manager across a binder. The thumb's travel truncates to the same integer for
        // several frames at a time on a long document, and submitting a rect identical
        // to the standing one buys nothing.
        if (want == excludedRect) return
        excludedRect = want
        ViewCompat.setSystemGestureExclusionRects(track, want?.let { listOf(it) } ?: emptyList())
    }

    /** No thumb for this document, and none still up from the last. */
    fun turnOff() {
        enabled = false
        hideNow()
    }

    /** The scroll thumb runs below the [px] of title bar floating over the document, wherever the bar is. */
    fun keepBelowBar(px: Int) {
        for (view in listOf(track, thumb)) {
            val params = view.layoutParams as ViewGroup.MarginLayoutParams
            if (params.topMargin == px) continue
            params.topMargin = px
            view.layoutParams = params
        }
    }

    /** The thumb [bottom] px up from the screen's foot and [end] px in from its end. */
    fun keepClear(bottom: Int, end: Int) {
        listOf(track to 0, thumb to thumbEndBase).forEach { (view, base) ->
            val params = view.layoutParams as ViewGroup.MarginLayoutParams
            if (params.bottomMargin == bottom && params.marginEnd == base + end) return@forEach
            params.bottomMargin = bottom
            params.marginEnd = base + end
            view.layoutParams = params
        }
    }

    // As the layout has it, before any room is kept for the phone's bars
    private val thumbEndBase by lazy { (thumb.layoutParams as ViewGroup.MarginLayoutParams).marginEnd }
}
