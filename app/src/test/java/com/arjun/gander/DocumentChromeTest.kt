package com.arjun.gander

import android.content.Context
import android.content.Intent
import android.content.pm.PackageInfo
import android.net.Uri
import android.os.Looper
import android.os.SystemClock
import android.view.InputDevice
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.accessibility.AccessibilityManager
import android.webkit.WebView
import android.widget.FrameLayout
import androidx.core.graphics.Insets
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.children
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.google.android.material.appbar.MaterialToolbar
import com.google.android.material.shape.MaterialShapeDrawable
import com.google.common.truth.Truth.assertThat
import com.google.common.truth.Truth.assertWithMessage
import java.time.Duration
import java.util.Locale
import java.util.concurrent.Executor
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Shadows.shadowOf
import org.robolectric.android.controller.ActivityController
import org.robolectric.shadows.ShadowWebView

/**
 * The title bar over a document, which goes up out of sight as the reader scrolls down it,
 * following the scrolling pixel for pixel. Issue #40.
 *
 * The WebView is Robolectric's, so nothing is drawn and nothing scrolls by itself: a scroll here
 * is the WebView moved to a place, with or without a finger on it first.
 */
@RunWith(AndroidJUnit4::class)
class DocumentChromeTest {

    @get:Rule val closing = ClosesActivities()

    private lateinit var context: Context

    @Before
    fun setUp() {
        context = ApplicationProvider.getApplicationContext()
        FixtureProvider.install()
        Thumbs.resetForTests()
    }

    /** The viewer for [fixture], its page loaded, as ViewerActivityTest opens one. */
    private fun open(fixture: String): ActivityController<ViewerActivity> {
        val uri = FixtureProvider.uriFor(fixture)
        val intent = Intent(context, ViewerActivity::class.java)
            .setAction(Intent.ACTION_VIEW)
            .setDataAndType(uri, context.contentResolver.getType(uri))
        val controller = closing.build(ViewerActivity::class.java, intent)
        controller.get().documentLoader = Executor { it.run() }
        return controller.setup().also { settle() }
    }

    private fun pdf(): ViewerActivity = open("six-pages.pdf").get()

    private val ViewerActivity.root get() = findViewById<ViewGroup>(R.id.root)
    private val ViewerActivity.toolbar get() = findViewById<MaterialToolbar>(R.id.toolbar)
    private val ViewerActivity.searchBar get() = findViewById<View>(R.id.searchBar)
    private val ViewerActivity.saveProgress get() = findViewById<View>(R.id.saveProgress)
    private val ViewerActivity.stage get() = findViewById<View>(R.id.container).parent as FrameLayout
    private val ViewerActivity.web
        get() = findViewById<FrameLayout>(R.id.container).children.filterIsInstance<WebView>().single()

    /** What holds the title bar over a document. */
    private val ViewerActivity.top get() = toolbar.parent as View

    private val ViewerActivity.floats get() = toolbar.parent !== root

    private val ViewerActivity.barUp get() = top.visibility == View.VISIBLE && top.translationY == 0f

    // All of it out of the frame, however tall it has been since
    private val ViewerActivity.barAway
        get() = top.visibility == View.INVISIBLE && top.translationY <= -top.height.toFloat()

    private fun settle() = shadowOf(Looper.getMainLooper()).idleFor(Duration.ofSeconds(1))

    private fun ViewerActivity.touch(action: Int, pointers: Int = 1, y: Float = 400f) {
        val now = SystemClock.uptimeMillis()
        val properties = Array(pointers) { i -> MotionEvent.PointerProperties().apply { id = i } }
        val coords = Array(pointers) { i -> MotionEvent.PointerCoords().apply { x = 100f + 50f * i; this.y = y } }
        val event = MotionEvent.obtain(now, now, action, pointers, properties, coords, 0, 0, 1f, 1f, 0, 0, 0, 0)
        web.dispatchTouchEvent(event)
        event.recycle()
    }

    private val secondFingerDown =
        MotionEvent.ACTION_POINTER_DOWN or (1 shl MotionEvent.ACTION_POINTER_INDEX_SHIFT)

    /** A finger put down and moved further than a tap goes, which is when Android starts a scroll. */
    private fun ViewerActivity.drag() {
        touch(MotionEvent.ACTION_DOWN)
        touch(MotionEvent.ACTION_MOVE, y = 300f)
    }

    /** A finger put down, the document moved to [y] under it, and the finger lifted. */
    private fun ViewerActivity.swipeTo(y: Int) {
        drag()
        web.scrollTo(0, y)
        touch(MotionEvent.ACTION_UP)
        settle()
    }

    /** How far up the bar has gone, in px. */
    private val ViewerActivity.gone get() = -top.translationY

    // ---------------------------------------------------------------
    // Where things are
    // ---------------------------------------------------------------

    @Test
    fun aDocumentsTitleBarFloatsOverItWithTheSearchAndSaveBarsUnderIt() {
        val viewer = pdf()

        assertThat(viewer.top.parent).isSameInstanceAs(viewer.stage)
        assertThat(viewer.searchBar.parent).isSameInstanceAs(viewer.top)
        assertThat(viewer.saveProgress.parent).isSameInstanceAs(viewer.top)
        // First, so a screen reader comes to it before the document, and drawn over everything
        // else in the frame all the same
        assertThat(viewer.stage.indexOfChild(viewer.top)).isEqualTo(0)
        val others = (viewer.stage as ViewGroup).children.filter { it !== viewer.top }
        others.forEach { assertThat(viewer.top.z).isGreaterThan(it.z) }
        assertThat(viewer.barUp).isTrue()
    }

    /** Material tints a bar deeper for every elevation under it, and floating is not one. */
    @Test
    fun theBarKeepsTheColourItHasOverEveryOtherFile() {
        // The card for a file Gander cannot read, whose bar sits above it
        val card = open("opaque.xyz").get()
        val viewer = pdf()
        fun MaterialToolbar.surface() = (background as MaterialShapeDrawable).resolvedTintColor
        assertThat(viewer.toolbar.surface()).isEqualTo(card.toolbar.surface())
    }

    @Test
    fun everyDocumentFloatsItsBarAndNothingElseDoes() {
        // The last is a file of no known format that reads as text, and so opens as text
        val documents = listOf(
            "six-pages.pdf", "report.docx", "letter.odt", "budget.xlsx", "deck.pptx", "notes.md", "plain.txt",
            "unknown.xyz",
        )
        documents.forEach { assertWithMessage(it).that(open(it).get().floats).isTrue() }

        // A model, a drawing, a zip and a file Gander cannot read
        val others = listOf("bracket.stl", "plate.dxf", "archive.zip", "opaque.xyz")
        others.forEach { assertWithMessage(it).that(open(it).get().floats).isFalse() }
        // A photo, a picture drawn by a page and a sound float theirs over the picture, as a video
        // does, and it never slides away as a document's does: see OverChromeTest
        val pictures = listOf("tiny.png", "anim.gif", "tone.wav")
        pictures.forEach { assertWithMessage(it).that(open(it).get().documentChrome).isNull() }
    }

    /**
     * On an engine too old to search in its page, a text file, Markdown and a deck have the
     * channel only to say where the reader is, and keep their bar standing as in 2.13, since the
     * WebView's own search could put a hit under a floating one. A Word document and a .odt still
     * float theirs: their page counter and night mode go over the channel.
     */
    @Test
    fun onAnEngineThatCantSearchItsPageOnlyPagedAndTurnedDocumentsFloatTheirBar() {
        ShadowWebView.setCurrentWebViewPackage(PackageInfo().apply {
            packageName = "com.google.android.webview"
            versionName = "100.0.4896.127"
        })
        listOf("deck.pptx", "notes.md", "plain.txt").forEach {
            assertWithMessage(it).that(open(it).get().floats).isFalse()
        }
        listOf("report.docx", "letter.odt").forEach {
            assertWithMessage(it).that(open(it).get().floats).isTrue()
        }
    }

    @Test
    fun thePageIsToldOnItsUrlHowMuchRoomToLeaveForTheBar() {
        val viewer = pdf()
        val url = Uri.parse(shadowOf(viewer.web).lastLoadedUrl)
        val dp = viewer.toolbar.layoutParams.height / viewer.resources.displayMetrics.density
        assertThat(url.getQueryParameter("top")!!.toFloat()).isWithin(0.05f).of(dp)
    }

    /** The card saying the WebView is too old to draw a PDF has nothing to scroll and no room left. */
    @Test
    fun aDocumentOnAWebViewTooOldToDrawItKeepsItsBarAbove() {
        ShadowWebView.setCurrentWebViewPackage(PackageInfo().apply {
            packageName = "com.google.android.webview"
            versionName = "100.0.4896.127"
        })
        val viewer = pdf()
        assertThat(viewer.floats).isFalse()
        assertThat(Uri.parse(shadowOf(viewer.web).lastLoadedUrl).getQueryParameter("top")).isNull()
    }

    // ---------------------------------------------------------------
    // Following the reader
    // ---------------------------------------------------------------

    @Test
    fun scrollingDownTakesTheBarAwayAndScrollingUpBringsItBack() {
        val viewer = pdf()
        assertThat(viewer.top.height).isGreaterThan(0)

        viewer.swipeTo(600)
        assertThat(viewer.barAway).isTrue()

        viewer.swipeTo(400)
        assertThat(viewer.barUp).isTrue()
    }

    @Test
    fun theBarFollowsTheScrollingPixelForPixel() {
        val viewer = pdf()
        val height = viewer.top.height
        assertThat(height).isGreaterThan(40)

        viewer.drag()
        viewer.web.scrollTo(0, 10)
        assertThat(viewer.gone).isEqualTo(10f)
        viewer.web.scrollTo(0, 30)
        assertThat(viewer.gone).isEqualTo(30f)
        viewer.web.scrollTo(0, 25)
        assertThat(viewer.gone).isEqualTo(25f)
        assertThat(viewer.top.visibility).isEqualTo(View.VISIBLE)

        // No further than all of it, and back from there at once
        viewer.web.scrollTo(0, 900)
        assertThat(viewer.barAway).isTrue()
        viewer.web.scrollTo(0, 890)
        assertThat(viewer.gone).isEqualTo(height - 10f)
        assertThat(viewer.top.visibility).isEqualTo(View.VISIBLE)
    }

    @Test
    fun letGoPartWayTheBarFinishesTheWayMostOfItHasGone() {
        val viewer = pdf()
        val height = viewer.top.height

        viewer.swipeTo(height * 3 / 10)
        assertThat(viewer.barUp).isTrue()

        viewer.swipeTo(height * 3 / 10 + height * 7 / 10)
        assertThat(viewer.barAway).isTrue()
    }

    /** A link to a heading, say: the finger never moved, so the reader did not scroll. */
    @Test
    fun aJumpATapMakesLeavesTheBar() {
        val viewer = pdf()
        viewer.touch(MotionEvent.ACTION_DOWN)
        viewer.touch(MotionEvent.ACTION_UP)
        viewer.web.scrollTo(0, 600)
        settle()
        assertThat(viewer.barUp).isTrue()
    }

    @Test
    fun aMouseWheelOrAKeyMovesTheBarAsAFingerDoes() {
        val viewer = pdf()
        val now = SystemClock.uptimeMillis()
        val coords = MotionEvent.PointerCoords().apply { setAxisValue(MotionEvent.AXIS_VSCROLL, -1f) }
        val properties = MotionEvent.PointerProperties().apply { toolType = MotionEvent.TOOL_TYPE_MOUSE }
        val wheel = MotionEvent.obtain(
            now, now, MotionEvent.ACTION_SCROLL, 1, arrayOf(properties), arrayOf(coords),
            0, 0, 1f, 1f, 0, 0, InputDevice.SOURCE_MOUSE, 0,
        )
        viewer.dispatchGenericMotionEvent(wheel)
        wheel.recycle()
        viewer.web.scrollTo(0, 600)
        settle()
        assertThat(viewer.barAway).isTrue()

        viewer.dispatchKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, KeyEvent.KEYCODE_PAGE_UP))
        viewer.web.scrollTo(0, 300)
        settle()
        assertThat(viewer.barUp).isTrue()
    }

    /** A jump to a page, a search hit or the page a document reopens at is not the reader scrolling. */
    @Test
    fun aScrollThePageMakesItselfLeavesTheBarWhereItIs() {
        val viewer = pdf()
        viewer.web.scrollTo(0, 600)
        settle()
        assertThat(viewer.barUp).isTrue()

        viewer.swipeTo(900)
        viewer.web.scrollTo(0, 300)
        settle()
        assertThat(viewer.barAway).isTrue()
    }

    @Test
    fun aFlingGoesOnMovingTheBarUntilTheDocumentStops() {
        val viewer = pdf()
        viewer.drag()
        viewer.touch(MotionEvent.ACTION_UP)
        // Still moving after the finger has lifted, for longer than the quiet that ends a fling
        // when nothing moves
        val looper = shadowOf(Looper.getMainLooper())
        looper.idleFor(Duration.ofMillis(100))
        viewer.web.scrollTo(0, 2)
        looper.idleFor(Duration.ofMillis(100))
        viewer.web.scrollTo(0, 600)
        settle()
        assertThat(viewer.barAway).isTrue()

        // Once it has stopped, what moves it next is the page
        viewer.web.scrollTo(0, 300)
        settle()
        assertThat(viewer.barAway).isTrue()
    }

    @Test
    fun reachingTheTopBringsTheBarBackWhoeverScrolled() {
        val viewer = pdf()
        viewer.swipeTo(600)
        assertThat(viewer.barAway).isTrue()

        viewer.web.scrollTo(0, 0)
        settle()
        assertThat(viewer.barUp).isTrue()
    }

    @Test
    fun aPinchLeavesTheBar() {
        val viewer = pdf()
        viewer.drag()
        viewer.touch(secondFingerDown, pointers = 2)
        viewer.web.scrollTo(0, 600)
        settle()
        assertThat(viewer.barUp).isTrue()
    }

    @Test
    fun aTwitchUnderTheFingerLeavesTheBar() {
        val viewer = pdf()
        viewer.swipeTo(600)
        // A finger that has not moved as far as Android needs to call it a scroll
        viewer.touch(MotionEvent.ACTION_DOWN)
        viewer.touch(MotionEvent.ACTION_MOVE, y = 401f)
        viewer.web.scrollTo(0, 598)
        settle()
        assertThat(viewer.barAway).isTrue()
    }

    // ---------------------------------------------------------------
    // Holding it up
    // ---------------------------------------------------------------

    private fun ViewerActivity.openSearch() {
        toolbar.menu.performIdentifierAction(R.id.action_search, 0)
        settle()
    }

    @Test
    fun theBarStaysWhileTheSearchBarIsOpen() {
        val viewer = pdf()
        viewer.openSearch()
        viewer.swipeTo(600)
        assertThat(viewer.barUp).isTrue()

        viewer.onBackPressedDispatcher.onBackPressed()
        assertThat(viewer.searchBar.visibility).isEqualTo(View.GONE)
        viewer.swipeTo(900)
        assertThat(viewer.barAway).isTrue()
    }

    /** The menu opened from the bar, or a box opened from that, takes the window's focus. */
    @Test
    fun theBarStaysUnderAMenuOrABoxOpenedFromIt() {
        val viewer = pdf()
        viewer.onWindowFocusChanged(false)
        viewer.swipeTo(600)
        assertThat(viewer.barUp).isTrue()

        viewer.onWindowFocusChanged(true)
        viewer.swipeTo(900)
        assertThat(viewer.barAway).isTrue()
    }

    @Test
    fun underAScreenReaderTheBarStays() {
        val viewer = pdf()
        shadowOf(viewer.getSystemService(AccessibilityManager::class.java))
            .setTouchExplorationEnabled(true)
        viewer.swipeTo(600)
        assertThat(viewer.barUp).isTrue()
    }

    // ---------------------------------------------------------------
    // The phone's bars, issue #90
    // ---------------------------------------------------------------

    private val ViewerActivity.phoneBarsAway get() = documentChrome!!.phoneBarsAway

    /**
     * The phone's bars, shown: a status bar at the top and three buttons at the bottom, with the
     * camera's strip at [cutout] and any navigation bar at the side at [sideBar].
     */
    private fun bars(
        cutout: Insets = Insets.NONE,
        sideBar: Insets = Insets.NONE,
        gestures: Boolean = false,
    ): WindowInsetsCompat {
        val status = Insets.of(0, 63, 0, 0)
        val navigation = Insets.add(Insets.of(0, 0, 0, if (gestures) 63 else 126), sideBar)
        // A gesture handle takes no taps, and buttons do, as the status bar does
        val tappable = if (gestures) Insets.add(status, sideBar) else Insets.add(status, navigation)
        return WindowInsetsCompat.Builder()
            .setInsets(WindowInsetsCompat.Type.tappableElement(), tappable)
            .setInsetsIgnoringVisibility(WindowInsetsCompat.Type.tappableElement(), tappable)
            .setInsets(WindowInsetsCompat.Type.statusBars(), status)
            .setInsets(WindowInsetsCompat.Type.navigationBars(), navigation)
            .setInsets(WindowInsetsCompat.Type.displayCutout(), cutout)
            .setInsetsIgnoringVisibility(WindowInsetsCompat.Type.statusBars(), status)
            .setInsetsIgnoringVisibility(WindowInsetsCompat.Type.navigationBars(), navigation)
            .setInsetsIgnoringVisibility(WindowInsetsCompat.Type.displayCutout(), cutout)
            .setVisible(WindowInsetsCompat.Type.systemBars(), true)
            .build()
    }

    private fun View.padding() = listOf(paddingLeft, paddingTop, paddingRight, paddingBottom)

    private fun View.margins() = (layoutParams as ViewGroup.MarginLayoutParams).let { listOf(it.bottomMargin, it.marginEnd) }

    @Test
    fun thePhonesBarsGoOnceAllOfTheTitleBarHasAndComeBackAsSoonAsItDoes() {
        val viewer = pdf()
        assertThat(viewer.phoneBarsAway).isFalse()

        // Part way, the clock is still there
        viewer.drag()
        viewer.web.scrollTo(0, viewer.top.height / 2)
        assertThat(viewer.phoneBarsAway).isFalse()
        viewer.web.scrollTo(0, 600)
        assertThat(viewer.phoneBarsAway).isTrue()

        // The first pixel of the title bar back brings them
        viewer.web.scrollTo(0, 599)
        assertThat(viewer.phoneBarsAway).isFalse()
        viewer.touch(MotionEvent.ACTION_UP)
        settle()

        viewer.swipeTo(900)
        assertThat(viewer.phoneBarsAway).isTrue()
        // However the document gets back to its top
        viewer.web.scrollTo(0, 0)
        settle()
        assertThat(viewer.phoneBarsAway).isFalse()
    }

    /** Hidden, a gesture handle would take no room from the page, and a back swipe would only bring it back. */
    @Test
    fun theNavigationBarGoesOnlyWhenItHasButtons() {
        val viewer = pdf()
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars())
        assertThat(viewer.documentChrome!!.buttons).isTrue()

        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars(gestures = true))
        assertThat(viewer.documentChrome!!.buttons).isFalse()

        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars(sideBar = Insets.of(0, 0, 126, 0), gestures = true))
        assertThat(viewer.documentChrome!!.buttons).isTrue()
    }

    @Test
    fun thePhonesBarsStayWhileTheTitleBarIsHeld() {
        val viewer = pdf()
        viewer.openSearch()
        viewer.swipeTo(600)
        assertThat(viewer.phoneBarsAway).isFalse()
        viewer.onBackPressedDispatcher.onBackPressed()

        viewer.swipeTo(900)
        assertThat(viewer.phoneBarsAway).isTrue()
        // A menu or a box over the page brings the title bar back, and the phone's bars with it
        viewer.onWindowFocusChanged(false)
        settle()
        assertThat(viewer.phoneBarsAway).isFalse()
    }

    @Test
    fun underAScreenReaderThePhonesBarsStay() {
        val viewer = pdf()
        shadowOf(viewer.getSystemService(AccessibilityManager::class.java))
            .setTouchExplorationEnabled(true)
        viewer.swipeTo(600)
        assertThat(viewer.phoneBarsAway).isFalse()
    }

    /** So the phone's bars can come and go without the page moving under them. */
    @Test
    fun theDocumentRunsUnderThePhonesBarsAndTheTitleBarReachesUpBehindTheClock() {
        val viewer = pdf()
        val barHeight = viewer.toolbar.layoutParams.height
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars())
        settle()

        assertThat(viewer.root.padding()).isEqualTo(listOf(0, 0, 0, 0))
        assertThat(viewer.toolbar.paddingTop).isEqualTo(63)
        assertThat(viewer.toolbar.layoutParams.height).isEqualTo(barHeight + 63)
        // The page leaves room for all of it, clock and all
        assertThat(viewer.top.height).isEqualTo(barHeight + 63)
        // What floats over the document keeps clear of the buttons at the bottom
        val readout = viewer.findViewById<View>(R.id.pageIndicator)
        val track = viewer.findViewById<View>(R.id.fastScrollTrack)
        val thumb = viewer.findViewById<View>(R.id.fastScrollThumb)
        val readoutBase = open("six-pages.pdf").get().findViewById<View>(R.id.pageIndicator).margins()[0]
        assertThat(readout.margins()[0]).isEqualTo(readoutBase + 126)
        assertThat(track.margins()[0]).isEqualTo(126)
        assertThat(thumb.margins()[0]).isEqualTo(126)

        // Hidden, nothing moves
        val hidden = WindowInsetsCompat.Builder(bars()).setVisible(WindowInsetsCompat.Type.systemBars(), false).build()
        ViewCompat.dispatchApplyWindowInsets(viewer.root, hidden)
        settle()
        assertThat(viewer.toolbar.paddingTop).isEqualTo(63)
        assertThat(viewer.top.height).isEqualTo(barHeight + 63)
    }

    /** Turned sideways, the page goes into the camera's strip, and the bar's buttons keep out of it. */
    @Test
    fun turnedSidewaysThePageGoesUnderTheCameraAndTheBarKeepsClearOfIt() {
        val viewer = pdf()
        val thumbEnd = viewer.findViewById<View>(R.id.fastScrollThumb).margins()[1]
        val searchEnd = viewer.searchBar.paddingEnd
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars(cutout = Insets.of(0, 0, 90, 0)))
        settle()

        assertThat(viewer.root.padding()).isEqualTo(listOf(0, 0, 0, 0))
        assertThat(viewer.toolbar.paddingRight).isEqualTo(90)
        assertThat(viewer.searchBar.paddingEnd).isEqualTo(searchEnd + 90)
        assertThat(viewer.findViewById<View>(R.id.fastScrollThumb).margins()[1]).isEqualTo(thumbEnd + 90)
        assertThat(viewer.findViewById<View>(R.id.fastScrollTrack).margins()[1]).isEqualTo(90)
    }

    /** As One UI puts its buttons turned sideways: kept clear of, the strip would stand empty once they had gone. */
    @Test
    fun theDocumentRunsUnderANavigationBarAtTheSideAndTheBarAndThumbKeepClearOfIt() {
        val viewer = pdf()
        val thumbEnd = viewer.findViewById<View>(R.id.fastScrollThumb).margins()[1]
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars(sideBar = Insets.of(0, 0, 126, 0)))
        settle()

        assertThat(viewer.root.padding()).isEqualTo(listOf(0, 0, 0, 0))
        assertThat(viewer.toolbar.paddingRight).isEqualTo(126)
        assertThat(viewer.findViewById<View>(R.id.fastScrollThumb).margins()[1]).isEqualTo(thumbEnd + 126)
    }

    // ---------------------------------------------------------------
    // What else follows it
    // ---------------------------------------------------------------

    /** The page's channel, opened as the page finishes loading. */
    private fun ViewerActivity.openChannel() =
        web.webViewClient.onPageFinished(web, shadowOf(web).lastLoadedUrl)

    /** Everything the app has said down the channel so far. */
    private fun ViewerActivity.said(): List<String> = shadowOf(web).createdPorts.single()[0].outgoingMessages

    private fun ViewerActivity.barHeight() = PortCommand.barHeight(documentChrome!!.heightDp())

    /** [px] in dp, as the bar's messages put it. */
    private fun ViewerActivity.dp(px: Int) =
        String.format(Locale.ROOT, "%.1f", px / resources.displayMetrics.density).removeSuffix(".0")

    @Test
    fun thePageIsToldTheBarsHeightAndHowMuchOfItIsOutOfSight() {
        val viewer = pdf()
        viewer.openChannel()
        val height = viewer.barHeight()
        assertThat(viewer.said()).containsExactly(height)

        viewer.drag()
        viewer.web.scrollTo(0, 20)
        viewer.web.scrollTo(0, 600)
        viewer.touch(MotionEvent.ACTION_UP)
        settle()
        viewer.swipeTo(300)
        assertThat(viewer.said()).containsExactly(
            height,
            PortCommand.barGone(viewer.dp(20)),
            PortCommand.barGone(viewer.dp(viewer.top.height)),
            PortCommand.barGone("0"),
        ).inOrder()
    }

    /**
     * A sheet's tabs keep clear of the buttons, and go down into the room they leave as they hide.
     * Robolectric hands the window empty insets whenever the bars change, where a phone hands it
     * its own, so the phone's are handed again after each step.
     */
    @Test
    fun thePageIsToldTheRoomTheNavigationButtonsTakeAndThatTheyHaveGone() {
        val viewer = pdf()
        viewer.openChannel()
        fun foot() = viewer.said().last { it.startsWith("f") }

        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars())
        assertThat(foot()).isEqualTo(PortCommand.footRoom(viewer.dp(126)))
        viewer.swipeTo(600)
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars())
        assertThat(foot()).isEqualTo(PortCommand.footRoom("0"))
        viewer.swipeTo(300)
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars())
        assertThat(foot()).isEqualTo(PortCommand.footRoom(viewer.dp(126)))
    }

    /** It never goes, so whatever the page holds at the foot stays clear of it. */
    @Test
    fun aGestureHandleKeepsItsRoomAtTheFoot() {
        val viewer = pdf()
        viewer.openChannel()
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars(gestures = true))
        viewer.swipeTo(600)
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars(gestures = true))
        assertThat(viewer.said().last { it.startsWith("f") }).isEqualTo(PortCommand.footRoom(viewer.dp(63)))
    }

    /** The search bar is the bar's too, so the page leaves room for both while it is open. */
    @Test
    fun thePageLeavesRoomForTheSearchBarWhileItIsOpen() {
        val viewer = pdf()
        viewer.openChannel()
        val alone = viewer.top.height
        val aloneSaid = viewer.barHeight()

        viewer.openSearch()
        assertThat(viewer.top.height).isGreaterThan(alone)
        assertThat(viewer.said().last()).isEqualTo(viewer.barHeight())
        assertThat(viewer.said().last()).isNotEqualTo(aloneSaid)

        viewer.onBackPressedDispatcher.onBackPressed()
        settle()
        assertThat(viewer.top.height).isEqualTo(alone)
        assertThat(viewer.said().last()).isEqualTo(aloneSaid)
    }

    /** A channel that opens after the bar has moved is told where it is. */
    @Test
    fun aChannelThatOpensLateIsToldWhereTheBarIs() {
        val viewer = pdf()
        viewer.swipeTo(600)
        viewer.openChannel()
        assertThat(viewer.said())
            .containsExactly(viewer.barHeight(), PortCommand.barGone(viewer.dp(viewer.top.height))).inOrder()
    }

    @Test
    fun theScrollThumbRunsBelowTheBar() {
        val viewer = pdf()
        val track = viewer.findViewById<View>(R.id.fastScrollTrack)
        val thumb = viewer.findViewById<View>(R.id.fastScrollThumb)
        fun View.marginTop() = (layoutParams as ViewGroup.MarginLayoutParams).topMargin

        assertThat(track.marginTop()).isEqualTo(viewer.top.height)
        assertThat(thumb.marginTop()).isEqualTo(viewer.top.height)
        viewer.openSearch()
        assertThat(track.marginTop()).isEqualTo(viewer.top.height)

        // Not with the bar as it slides: one place, wherever the bar is
        viewer.swipeTo(600)
        assertThat(track.marginTop()).isEqualTo(viewer.top.height)
    }

    // ---------------------------------------------------------------
    // A renderer that goes
    // ---------------------------------------------------------------

    @Test
    fun theCardForARendererThatHasGoneHasItsBarAboveIt() {
        // The card for a file Gander cannot read, whose bar sits above it
        val card = open("opaque.xyz").get()
        val viewer = pdf()
        viewer.swipeTo(600)

        val web = viewer.web
        web.webViewClient.onRenderProcessGone(web, rendererReclaimed())
        settle()

        assertThat(viewer.documentChrome).isNull()
        val parts = listOf<(ViewerActivity) -> View>({ it.toolbar }, { it.searchBar }, { it.saveProgress })
        parts.forEach { part ->
            assertThat(part(viewer).parent).isSameInstanceAs(viewer.root)
            assertThat(viewer.root.indexOfChild(part(viewer))).isEqualTo(card.root.indexOfChild(part(card)))
        }
        assertThat(viewer.toolbar.translationY).isEqualTo(0f)
        assertThat(viewer.toolbar.visibility).isEqualTo(View.VISIBLE)
        val track = viewer.findViewById<View>(R.id.fastScrollTrack)
        assertThat((track.layoutParams as ViewGroup.MarginLayoutParams).topMargin).isEqualTo(0)

        // And the phone's bars back, kept clear of as every other file keeps clear of them
        assertThat(viewer.toolbar.padding()).isEqualTo(card.toolbar.padding())
        assertThat(viewer.toolbar.layoutParams.height).isEqualTo(card.toolbar.layoutParams.height)
        ViewCompat.dispatchApplyWindowInsets(viewer.root, bars())
        assertThat(viewer.root.padding()).isEqualTo(listOf(0, 63, 0, 126))
    }
}
