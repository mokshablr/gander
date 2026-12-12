package io.github.shashwat42.binder

import android.view.View

/**
 * How long the page readout stays up after the last scroll, and how long it
 * takes to arrive and leave.
 *
 * Two seconds rather than the usual one and a half because the pill is a tap
 * target as well as a readout, and one and a half races the hand of somebody
 * who has just decided to reach for it.
 */
private const val OVERLAY_IDLE_MS = 2000L
private const val OVERLAY_FADE_IN_MS = 120L
private const val OVERLAY_FADE_OUT_MS = 180L

/**
 * An overlay that shows itself while the reader scrolls and puts itself away once
 * they stop.
 *
 * The page readout and the scroll thumb want the same six transitions in the same
 * three timings, and the second was written by copying the first. What separates
 * them is data rather than logic: the thumb brings its track up and down with it
 * and settles to INVISIBLE, because the track's height is what the thumb is
 * measured from and a gone view is never measured, while the pill has nothing
 * beside it and settles to GONE.
 *
 * Whether it is up is tracked here rather than read off the view. A scroll delivers
 * an event per frame, and asking the view would restart the fade on every one of
 * them: a fresh animator each frame never reaches the end of itself, so the overlay
 * would sit part-faded for as long as somebody kept scrolling.
 */
internal class AutoHide(
    private val view: View,
    private val hidden: Int,
    private val companion: View? = null,
    private val canFade: () -> Boolean = { true },
    private val onSettled: () -> Unit = {},
) {
    private var up = false
    private val hide = Runnable { if (canFade()) fadeOut() }

    /** Up if it is not already. The idle countdown is the caller's to start. */
    fun show() {
        if (up) return
        up = true
        view.animate().cancel()
        view.alpha = 0f
        view.visibility = View.VISIBLE
        companion?.visibility = View.VISIBLE
        view.animate().alpha(1f).setDuration(OVERLAY_FADE_IN_MS).start()
    }

    /** Up now, at full alpha, and staying: for as long as a finger is on it. */
    fun pin() {
        up = true
        view.animate().cancel()
        view.removeCallbacks(hide)
        view.visibility = View.VISIBLE
        companion?.visibility = View.VISIBLE
        view.alpha = 1f
    }

    fun restartIdle() {
        view.removeCallbacks(hide)
        view.postDelayed(hide, OVERLAY_IDLE_MS)
    }

    fun cancelIdle() {
        view.removeCallbacks(hide)
    }

    fun fadeOut() {
        up = false
        view.animate().cancel()
        view.animate().alpha(0f).setDuration(OVERLAY_FADE_OUT_MS).withEndAction {
            view.visibility = hidden
            companion?.visibility = hidden
            onSettled()
        }.start()
    }

    /** Straight off, with no fade: for a document that has stopped being one. */
    fun hideNow() {
        up = false
        view.removeCallbacks(hide)
        view.animate().cancel()
        view.visibility = hidden
        companion?.visibility = hidden
        onSettled()
    }
}
