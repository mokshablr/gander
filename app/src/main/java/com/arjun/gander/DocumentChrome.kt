package com.arjun.gander

import android.os.Build
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.LinearLayout
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import java.util.Locale
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.roundToInt

/**
 * The title bar over a document: it goes up out of sight as the reader scrolls down and comes back
 * as they scroll up or reach the top. Issue #40.
 *
 * It follows the scrolling pixel for pixel, as Chrome's bar does, so a short scroll moves it a
 * little and at the top of a document it moves as part of the page. Let go of it part way and it
 * finishes going whichever way most of it has already gone.
 *
 * It floats over the page rather than sitting above it, so the page is never resized and the text
 * never jumps as it comes and goes. The page keeps the bar's height clear at the top of the
 * document instead, told it on the URL and over the channel as it changes, which is why only a
 * document whose page has the channel gets this. The search bar and the save bar ride with it.
 *
 * Once all of it has gone, the phone's status bar goes too, and its navigation buttons if it has
 * them, and they come back as soon as the bar starts to, issue #90. So the document runs under
 * both bars, and into the camera's strip turned sideways, all the time, and the bar reaches up
 * behind the clock in its own colour: their coming and going moves nothing. A swipe in from the
 * edge shows them for a moment over the page. A gesture handle stays: hidden, it takes no room
 * from the page, and a back swipe would only bring it back, needing a second swipe to go back.
 *
 * Only the reader's own scrolling moves the bar: a jump to a page, a search hit, a link tapped or
 * the place a document reopens at leaves it where it is. It stays, and the phone's bars with it,
 * while the search bar is open, while a menu or box opened from it is up, and under a screen
 * reader, which cannot reach a view that has gone out of sight.
 */
internal class DocumentChrome(
    private val activity: AppCompatActivity,
    private val night: NightChrome,
    private val screenReader: () -> Boolean,
    /** Says something to the page, over the channel once there is one. */
    private val tellPage: (String) -> Unit,
    /** How much of the top of the document the bar covers, in px, for the scroll thumb's track. */
    private val covered: (Int) -> Unit,
    /** How every other viewer keeps clear of the phone's bars, put back by [land]. */
    private val keepClear: (View) -> Unit,
    /**
     * How far from the bottom and the end of the screen what floats over the document stays, in
     * px, to keep clear of the phone's bars and the camera whether they are showing or not.
     */
    private val keepClearOf: (bottom: Int, end: Int) -> Unit,
) {
    private val root: ViewGroup = activity.findViewById(R.id.root)
    private val toolbar: View = activity.findViewById(R.id.toolbar)
    private val searchBar: View = activity.findViewById(R.id.searchBar)
    private val saveProgress: View = activity.findViewById(R.id.saveProgress)
    private val stage = activity.findViewById<View>(R.id.container).parent as FrameLayout
    private val density = activity.resources.displayMetrics.density

    /** The title bar, the search bar and the save bar, over the top of the document. */
    private val top = LinearLayout(activity).apply {
        orientation = LinearLayout.VERTICAL
        // The bars' own shadows fall on the document below this strip, as they did on the page
        // when it sat under them
        clipChildren = false
        clipToPadding = false
        // First in the frame, so a screen reader comes to it before the document, and drawn over
        // the document all the same by standing higher. Not by elevation, which Material adds to
        // the toolbar's own and tints its surface deeper for.
        translationZ = toolbar.elevation
    }

    // As float() found them, for land()
    private val parts = listOf(toolbar, searchBar, saveProgress)
    private val partsAt = parts.map { root.indexOfChild(it) }

    // The room each part keeps for itself, before any for the phone's bars or the camera
    private val toolbarHeight = toolbar.layoutParams.height
    private val toolbarPadding = listOf(toolbar.paddingLeft, toolbar.paddingTop, toolbar.paddingRight)
    private val searchPadding = searchBar.paddingStart to searchBar.paddingEnd

    private val window = activity.window
    private val bars = WindowCompat.getInsetsController(window, window.decorView)
    private val barsBehaviour = bars.systemBarsBehavior

    /** Whether the phone's bars have been hidden, since the title bar has gone. */
    var phoneBarsAway = false
        private set

    /** Whether the navigation bar holds buttons, rather than a gesture handle that takes no taps. */
    var buttons = false
        private set

    private val slop = ViewConfiguration.get(activity).scaledTouchSlop
    private val main = Handler(Looper.getMainLooper())

    /** The height the page was last told, in px. */
    private var told = 0

    /** How much of the bar is out of sight, in dp, as the page was last told it. */
    private var toldGone = "0"

    /** The navigation bar's height at the foot of the screen, in px, whether it is showing or not. */
    private var navigationFoot = 0

    /** How much of the foot of the screen the keyboard covers, in px, and 0 while it is down. */
    private var keyboard = 0

    /** The room at the foot of the screen, in dp, as the page was last told it. */
    private var toldFoot = "0"

    fun float() {
        parts.forEach { root.removeView(it) }
        parts.forEach { top.addView(it) }
        stage.addView(top, 0, FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.TOP
        ))
        top.addOnLayoutChangeListener(heightChanged)

        // Below Android 15 the window keeps clear of the bars itself unless told not to, and
        // paints the status bar over the strip the title bar now reaches up into
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.VANILLA_ICE_CREAM) {
            WindowCompat.setDecorFitsSystemWindows(window, false)
        }
        night.barsOverPage = true
        // Below Android 11 a window turned sideways keeps out of the camera's strip, and from 15
        // it goes in by default anyway. SHORT_EDGES is the most Android 9 and 10 allow.
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            window.attributes = window.attributes.apply {
                layoutInDisplayCutoutMode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
                } else {
                    WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
                }
            }
        }
        // Hidden, they come back for a swipe in from the edge and go again by themselves, and a
        // touch still reaches the page
        bars.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE

        ViewCompat.setOnApplyWindowInsetsListener(root) { _, insets ->
            keepClearOfBars(insets)
            WindowInsetsCompat.CONSUMED
        }
        // As the window has them already, if it does, so the URL the page loads from has the
        // bar's whole height rather than a first guess the channel corrects
        ViewCompat.getRootWindowInsets(root)?.let(::keepClearOfBars)
        ViewCompat.requestApplyInsets(root)
    }

    /**
     * Where the bars can be rather than where they are, so their coming and going moves nothing.
     * The document goes under the status bar, the navigation bar and the camera, and the title
     * bar keeps its buttons clear of them. A navigation bar at the side, where One UI puts its
     * buttons turned sideways, stands over the page's edge while the title bar is up: kept clear
     * of, its strip would stand empty once they had gone, which is the room #90 asked for.
     */
    private fun keepClearOfBars(insets: WindowInsetsCompat) {
        val navigation = insets.getInsetsIgnoringVisibility(WindowInsetsCompat.Type.navigationBars())
        val tappable = insets.getInsetsIgnoringVisibility(WindowInsetsCompat.Type.tappableElement())
        val hadButtons = buttons
        val measured = (navigation.bottom > 0 && tappable.bottom > 0) ||
            (navigation.left > 0 && tappable.left > 0) || (navigation.right > 0 && tappable.right > 0)
        // Below Android 11 the tappable insets are the ones in force, none while hidden buttons are
        // away, and reading that as a gesture handle would bring the buttons back to be hidden again
        buttons = if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R && phoneBarsAway) hadButtons else measured
        // Switched in Settings while they were away
        if (phoneBarsAway && buttons != hadButtons) hidePhoneBars()
        val clear = insets.getInsetsIgnoringVisibility(
            WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout()
        )
        // The document ends where the keyboard begins, so a search hit is looked for in, and brought to,
        // the part still on screen, and the last lines can be scrolled up into it
        keyboard = insets.getInsets(WindowInsetsCompat.Type.ime()).bottom
        root.setPadding(0, 0, 0, keyboard)
        val left = clear.left
        val right = clear.right
        toolbar.setPadding(
            toolbarPadding[0] + left, toolbarPadding[1] + clear.top, toolbarPadding[2] + right, toolbar.paddingBottom
        )
        val params = toolbar.layoutParams
        if (params.height != toolbarHeight + clear.top) {
            params.height = toolbarHeight + clear.top
            toolbar.layoutParams = params
        }
        val rtl = root.layoutDirection == View.LAYOUT_DIRECTION_RTL
        val start = if (rtl) right else left
        val end = if (rtl) left else right
        searchBar.setPaddingRelative(
            searchPadding.first + start, searchBar.paddingTop, searchPadding.second + end, searchBar.paddingBottom
        )
        // The navigation bar is over the keyboard rather than the document while that is up
        keepClearOf(if (keyboard > 0) 0 else clear.bottom, end)
        navigationFoot = navigation.bottom
        tellFoot()
    }

    /** Back above the document, for the card that stands in for a document whose renderer has gone. */
    fun land() {
        top.removeOnLayoutChangeListener(heightChanged)
        top.animate().cancel()
        main.removeCallbacks(stopSteering)
        main.removeCallbacks(cover)
        stage.removeView(top)
        top.removeAllViews()
        parts.zip(partsAt).forEach { (part, at) -> root.addView(part, at) }
        covered(0)

        toolbar.setPadding(toolbarPadding[0], toolbarPadding[1], toolbarPadding[2], toolbar.paddingBottom)
        toolbar.layoutParams = toolbar.layoutParams.apply { height = toolbarHeight }
        searchBar.setPaddingRelative(
            searchPadding.first, searchBar.paddingTop, searchPadding.second, searchBar.paddingBottom
        )
        keepClearOf(0, 0)
        phoneBarsAway = false
        bars.show(WindowInsetsCompat.Type.systemBars())
        bars.systemBarsBehavior = barsBehaviour
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            // The theme names no mode, so this is the one every other viewer has
            window.attributes = window.attributes.apply {
                layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_DEFAULT
            }
        }
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.VANILLA_ICE_CREAM) {
            WindowCompat.setDecorFitsSystemWindows(window, true)
        }
        night.barsOverPage = false
        keepClear(root)
        ViewCompat.requestApplyInsets(root)
    }

    /** The bar's height in dp, for the URL the page is loaded from. */
    fun heightDp(): String = dp(if (top.height > 0) top.height else toolbar.layoutParams.height)

    /** What the page has to be told once the channel is open, since it was told only the URL. */
    fun replay() {
        tellPage(PortCommand.barHeight(heightDp()))
        if (toldGone != "0") tellPage(PortCommand.barGone(toldGone))
        if (toldFoot != "0") tellPage(PortCommand.footRoom(toldFoot))
    }

    /**
     * The room the navigation bar takes at the foot of the screen, in dp, for the URL the page is
     * loaded from: what the page holds there, a sheet's tabs say, keeps clear of its buttons and
     * goes down into the room they leave as they hide. A gesture handle stays, and keeps its room.
     */
    fun footDp(): String = dp(if ((phoneBarsAway && buttons) || keyboard > 0) 0 else navigationFoot)

    private fun tellFoot() {
        val foot = footDp()
        if (foot == toldFoot) return
        toldFoot = foot
        tellPage(PortCommand.footRoom(foot))
    }

    private val heightChanged = View.OnLayoutChangeListener { _, _, t, _, b, _, _, _, _ ->
        val height = b - t
        if (height == told) return@OnLayoutChangeListener
        told = height
        tellPage(PortCommand.barHeight(dp(height)))
        // Outside the layout pass that reported it, which a new margin would otherwise re-enter
        main.removeCallbacks(cover)
        main.post(cover)
    }

    private val cover = Runnable { covered(told) }

    private fun dp(px: Int): String = String.format(Locale.ROOT, "%.1f", px / density).removeSuffix(".0")

    // ---------------------------------------------------------------
    // Following the reader's scrolling
    // ---------------------------------------------------------------

    /**
     * Whether the reader is what is moving the document: a finger dragging it, the fling it left,
     * the scroll thumb, a mouse wheel or a key.
     */
    private var steering = false
    private var fingers = 0
    private var downX = 0f
    private var downY = 0f
    private val stopSteering = Runnable {
        steering = false
        settle()
    }

    /**
     * A touch on the document. Every touch the document is given comes through here, so that a
     * scroll can be told from one the page made for itself. A finger steers once it has moved
     * further than a tap does, so a jump that a tap makes, to a heading from a contents link say,
     * leaves the bar where it is.
     */
    fun touched(event: MotionEvent) {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                main.removeCallbacks(stopSteering)
                steering = false
                fingers = 1
                downX = event.x
                downY = event.y
            }
            MotionEvent.ACTION_MOVE ->
                if (fingers == 1 && hypot(event.x - downX, event.y - downY) > slop) steering = true
            MotionEvent.ACTION_POINTER_DOWN -> fingers = event.pointerCount
            MotionEvent.ACTION_POINTER_UP -> fingers = event.pointerCount - 1
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                fingers = 0
                if (steering) quietAfter() else settle()
            }
        }
    }

    /** The scroll thumb taken hold of, which moves the document from the finger's first move. */
    fun grabbed() {
        main.removeCallbacks(stopSteering)
        steering = true
        fingers = 1
    }

    /** A mouse wheel, a touchpad or a key is moving the document, which is the reader too. */
    fun nudged() {
        if (fingers > 0) return
        steering = true
        quietAfter()
    }

    // A fling goes on after the finger lifts, and is still the reader's
    private fun quietAfter() {
        main.removeCallbacks(stopSteering)
        main.postDelayed(stopSteering, QUIET_MS)
    }

    /** The document moved from [oldY] to [y]. */
    fun scrolled(y: Int, oldY: Int) {
        // A pinch moves the document about as it zooms, which is not the reader going anywhere
        if (steering && fingers <= 1) {
            if (fingers == 0) quietAfter()
            follow(y - oldY)
        }
        // However the document got there, the whole bar is back at the top
        if (y <= 0) show(true)
    }

    /** Up by as much as the document went down, and down by as much as it came back. */
    private fun follow(dy: Int) {
        if (dy == 0 || held()) return
        val y = (top.translationY - dy).coerceIn(-top.height.toFloat(), 0f)
        if (y == top.translationY) return
        top.animate().cancel()
        place(y)
    }

    /** Let go of part way, the bar finishes going whichever way most of it has gone. */
    private fun settle() {
        val y = top.translationY
        val height = top.height.toFloat()
        if (y < 0f && y > -height) show(y > -height / 2)
    }

    // ---------------------------------------------------------------
    // Holding it up
    // ---------------------------------------------------------------

    private var searching = false
    private var focused = true

    /** The search bar opened or closed: the title bar stays for as long as it is open. */
    fun searching(open: Boolean) {
        searching = open
        if (open) show(true)
    }

    /** A menu or a box opened from the bar takes the window's focus; the bar stays under it. */
    fun focusChanged(hasFocus: Boolean) {
        focused = hasFocus
        if (!hasFocus) show(true)
        // Some phones bring hidden bars back with the focus, so they are told again
        else if (phoneBarsAway) hidePhoneBars()
    }

    private fun held() = searching || !focused || screenReader()

    /** All of the bar on screen, or none of it, in the time the rest of the way takes. */
    private fun show(visible: Boolean) {
        val height = top.height.toFloat()
        val y = if (visible || held()) 0f else -height
        top.animate().cancel()
        val distance = abs(y - top.translationY)
        if (distance == 0f || height <= 0f) {
            place(y)
            return
        }
        top.visibility = View.VISIBLE
        top.animate().translationY(y).setDuration((SLIDE_MS * distance / height).toLong())
            // The sheet tabs held under the bar follow it frame by frame here too
            .setUpdateListener { moved() }
            .withEndAction { place(y) }
            .start()
    }

    /** The bar put [y] px above where all of it shows, so 0 or less. */
    private fun place(y: Float) {
        top.translationY = y
        // Out of sight as well as out of the way, so nothing in it can be reached by a key
        top.visibility = if (top.height > 0 && y <= -top.height) View.INVISIBLE else View.VISIBLE
        moved()
    }

    private fun moved() {
        tellWhere()
        phoneBars()
    }

    /** The phone's bars gone while all of the title bar is, and back the moment any of it is. */
    private fun phoneBars() {
        val away = top.height > 0 && top.translationY <= -top.height
        if (away == phoneBarsAway) return
        phoneBarsAway = away
        if (away) hidePhoneBars() else bars.show(WindowInsetsCompat.Type.systemBars())
        tellFoot()
    }

    private fun hidePhoneBars() {
        bars.hide(WindowInsetsCompat.Type.statusBars())
        if (buttons) bars.hide(WindowInsetsCompat.Type.navigationBars()) else bars.show(WindowInsetsCompat.Type.navigationBars())
    }

    private fun tellWhere() {
        val gone = dp(-top.translationY.roundToInt())
        if (gone == toldGone) return
        toldGone = gone
        tellPage(PortCommand.barGone(gone))
    }

    private companion object {
        /** What Material gives a bar that leaves on scroll, for the whole bar; less of it takes less. */
        const val SLIDE_MS = 200L

        /** How long the document has to sit still after the finger lifts for a fling to be over. */
        const val QUIET_MS = 150L
    }
}

/**
 * Edge to edge is enforced from targetSdk 35 on, so push the layout out of the
 * status bar, display cutout and navigation bar areas.
 */
internal fun padForSystemBars(root: View) = padFor(root, 0)

/** The same for a viewer, and out of the keyboard's, which would cover what a search finds. */
internal fun padForBarsAndKeyboard(root: View) = padFor(root, WindowInsetsCompat.Type.ime())

private fun padFor(root: View, besides: Int) {
    ViewCompat.setOnApplyWindowInsetsListener(root) { v, insets ->
        val bars = insets.getInsets(
            WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout() or besides
        )
        v.setPadding(bars.left, bars.top, bars.right, bars.bottom)
        WindowInsetsCompat.CONSUMED
    }
}
