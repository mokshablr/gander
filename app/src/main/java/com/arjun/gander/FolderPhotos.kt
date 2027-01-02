package com.arjun.gander

import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.DocumentsContract
import android.view.Menu
import android.view.MenuItem
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.annotation.RequiresApi
import androidx.appcompat.app.AppCompatActivity
import androidx.core.net.toUri
import androidx.core.view.children
import androidx.core.view.forEach
import androidx.lifecycle.Lifecycle
import com.davemorrissey.labs.subscaleview.ImageSource
import com.davemorrissey.labs.subscaleview.SubsamplingScaleImageView
import com.google.android.material.appbar.MaterialToolbar
import com.google.android.material.progressindicator.LinearProgressIndicator

/**
 * A picture on its own, or a photo with its folder's other photos a swipe away: the bars over
 * it, Rotate, Delete and picking several to delete together. Issues #71 and #75. The viewer
 * keeps one and passes saved state and Back through, as it does for [PlayerScreen].
 */
internal class FolderPhotos(
    private val activity: AppCompatActivity,
    private val host: Host,
) {

    /** What the photos need of the viewer around them. */
    interface Host : TrashPrompt.Worker {
        val readout: PageReadout
        val nightChrome: NightChrome

        fun touchExplorationOn(): Boolean

        fun applySystemBarInsets(root: View)

        /** A picture that moves, or one the tiling view can't draw, drawn by a page. */
        fun showWeb(container: FrameLayout, uri: Uri, kind: FileKind, name: String, ext: String)

        fun dropWeb()

        /** Share, Save a copy and the rest, pointed at the photo on show. */
        fun pointActionsAt(toolbar: MaterialToolbar, uri: Uri, name: String, ext: String, mime: String?)

        /** The title bar has been given another title. */
        fun titled()

        /** Whether a copy is being saved, whose bar the one under the title bar is first. */
        fun copying(): Boolean
    }

    companion object {
        private const val STATE_PHOTO = "photo"
        private const val STATE_PICKED = "picked"
        private const val STATE_TURNS = "turns"

        /** The photo swiped to before the viewer was made again, as [save] kept it. */
        fun swipedTo(state: Bundle?): Uri? = state?.getString(STATE_PHOTO)?.toUri()

        private val MATCH get() = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT
        )
    }

    /** The photos of the folder a photo was opened from, a swipe apart. */
    var photoPager: PhotoPager? = null
        private set

    /** Android's prompt to move photos to its trash. See PhotoTrash.kt. */
    private val bin = TrashPrompt(activity, host, ::trashed, ::binBusy)

    /**
     * The photos picked to delete together, by address, while the title bar is given over to
     * picking them, and null while it isn't. Android's one prompt then covers them all, where
     * Delete alone brings it up for each photo. Issue #75.
     */
    private var picked: MutableSet<String>? = null

    /** The photos picked before the viewer was made again, taken up once the folder is read. */
    private var pickedBefore: List<String>? = null

    /** What the title bar's menu showed before it was given over to picking, to put back. */
    private var shownBeforePicking = emptyList<Int>()

    /**
     * Whether the folder around a photo has been read. Delete waits for it, since a photo deleted
     * before it would leave a viewer that knows of no other photo to show, and close.
     */
    private var photosListed = false

    /** The title bar and the phone's bars over a picture, which a tap on it hides. See [OverChrome]. */
    var pictureChrome: OverChrome? = null
        private set

    /** Where the page readout sits above the foot of the screen, as the layout has it. */
    private var readoutLift = 0

    /** A still photo opened alone, and the tiling view drawing it. */
    private var lonePhoto: Pair<Uri, StillPhotoView>? = null

    /** How far the reader has turned each photo, by its address, for as long as the viewer is open. Issue #71. */
    private val turns = mutableMapOf<String, Int>()

    /** Rotate, offered for a photo the tiling view draws. */
    private var rotateItem: MenuItem? = null

    /** Whether photos are being picked, when the title bar is given over to picking them. */
    val picking get() = picked != null

    fun save(outState: Bundle) {
        photoPager?.let { outState.putString(STATE_PHOTO, it.shown.toString()) }
        bin.save(outState)
        picked?.let { outState.putStringArrayList(STATE_PICKED, ArrayList(it)) }
        outState.putBundle(STATE_TURNS, Bundle().apply { turns.forEach { (photo, turn) -> putInt(photo, turn) } })
    }

    fun restore(state: Bundle?) {
        bin.restore(state)
        pickedBefore = state?.getStringArrayList(STATE_PICKED)
        state?.getBundle(STATE_TURNS)?.let { saved ->
            saved.keySet().forEach { photo -> turns[photo] = saved.getInt(photo) }
        }
    }

    /** Rotate, set up once the title bar exists. */
    fun setUpRotate(toolbar: MaterialToolbar) {
        rotateItem = toolbar.menu.findItem(R.id.action_rotate).apply {
            setOnMenuItemClickListener { turnPhoto(); true }
        }
        updateRotate()
    }

    /** A tap on a picture the page draws, which hides the bars over it or brings them back. */
    fun tapped() {
        pictureChrome?.toggle()
    }

    /**
     * The page has gone, with the photos that were in it, which a moving one plays in: Delete
     * and the picking of several go too.
     */
    fun pageGone(menu: Menu) {
        if (picked != null) stopPicking()
        pickedBefore = null
        menu.findItem(R.id.action_delete)?.isVisible = false
        menu.findItem(R.id.action_select)?.isVisible = false
    }

    /**
     * Asks Android to move the photo on screen to its trash, or the photos picked while photos
     * are being picked, which it does once the person says yes in its own prompt. See
     * PhotoTrash.kt.
     */
    @RequiresApi(Build.VERSION_CODES.R)
    private fun askToTrash(photo: Uri) {
        val picking = picked?.toList()
        if (picking == null) {
            // Swiped on or left while the prompt was got ready, it would ask about a photo off screen
            bin.ask(listOf(photo)) { showing(photo) }
        } else {
            // Or about photos picked or let go since
            bin.ask(picking.map { it.toUri() }) { inFront() && picked?.toList() == picking }
        }
    }

    /**
     * After a yes in Android's prompt, the photos that have left their folder leave the viewer.
     * The viewer closes where nothing is left to show: after the only photo, or when it was made
     * again while the prompt was up, around a photo that has now gone.
     */
    private fun trashed(gone: List<Uri>, stayed: List<Uri>, forGood: Boolean) {
        Toast.makeText(activity, trashWord(activity, gone.size, stayed.size, forGood = forGood), Toast.LENGTH_SHORT).show()
        if (gone.isEmpty()) return
        // What was picked has been dealt with, as far as it could be
        pickedBefore = null
        if (picked != null) stopPicking()
        if (photoPager?.drop(gone) != true) activity.finish()
    }

    /**
     * The bar under the title bar runs while Android's prompt is got ready or its answer looked
     * into. Left alone while a copy is being saved, whose bar it is first.
     */
    private fun binBusy(busy: Boolean) {
        if (host.copying()) return
        activity.findViewById<LinearProgressIndicator>(R.id.saveProgress).apply {
            // Set while out of sight, the only time the bar lets its kind be changed
            if (busy) isIndeterminate = true
            visibility = if (busy) View.VISIBLE else View.GONE
        }
    }

    private fun inFront() = !activity.isFinishing && activity.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)

    /** Whether [photo] is the one on screen, with the viewer in front. */
    private fun showing(photo: Uri): Boolean =
        inFront() && photoPager?.shown?.let(DocumentsContract::getDocumentId) == DocumentsContract.getDocumentId(photo)

    /**
     * Gives the title bar over to picking photos to delete together, starting with [photos]: it
     * says how many are picked, and holds a button that picks the photo on screen or lets it go,
     * and Delete, which then asks about all of them. Swiping goes on as before. Back, or the
     * bar's cross, ends it.
     */
    private fun pickPhotos(photos: List<String>) {
        val toolbar = activity.findViewById<MaterialToolbar>(R.id.toolbar)
        if (picked == null) shownBeforePicking = toolbar.menu.children.filter { it.isVisible }.map { it.itemId }.toList()
        picked = LinkedHashSet(photos)
        pickBackCallback.isEnabled = true
        // Up, if a tap had put the bars away, since what picks a photo is in one of them
        pictureChrome?.show(true)
        drawPicking()
    }

    private fun pickOrLetGo(photo: Uri) {
        val picking = picked ?: return
        val key = photo.toString()
        if (!picking.remove(key)) picking += key
        drawPicking()
    }

    /** The title bar back to the photo on screen, with nothing picked any more. */
    fun stopPicking() {
        picked = null
        pickBackCallback.isEnabled = false
        val toolbar = activity.findViewById<MaterialToolbar>(R.id.toolbar)
        toolbar.setNavigationIcon(R.drawable.ic_back)
        toolbar.setNavigationContentDescription(R.string.back)
        toolbar.menu.forEach { it.isVisible = it.itemId in shownBeforePicking }
        toolbar.menu.findItem(R.id.action_delete).apply {
            isEnabled = true
            icon?.alpha = 255
        }
        // The name of the photo on screen now, and its own Delete, Rotate and the rest
        photoPager?.announce()
    }

    /** The title bar while photos are picked, drawn again as one is picked, let go or swiped to. */
    private fun drawPicking() {
        val picking = picked ?: return
        val toolbar = activity.findViewById<MaterialToolbar>(R.id.toolbar)
        toolbar.title =
            if (picking.isEmpty()) activity.getString(R.string.select_photos)
            else activity.resources.getQuantityString(R.plurals.photos_selected, picking.size, picking.size)
        host.titled()
        toolbar.setNavigationIcon(R.drawable.ic_close)
        toolbar.setNavigationContentDescription(R.string.stop_selecting)
        toolbar.menu.forEach { it.isVisible = it.itemId == R.id.action_pick || it.itemId == R.id.action_delete }
        val on = photoPager?.shown?.toString() in picking
        toolbar.menu.findItem(R.id.action_pick).apply {
            setIcon(if (on) R.drawable.ic_pick_on else R.drawable.ic_pick_off)
            setTitle(if (on) R.string.unselect_photo else R.string.select_photo)
        }
        // Delete has nothing to ask about until a photo is picked
        toolbar.menu.findItem(R.id.action_delete).apply {
            isEnabled = picking.isNotEmpty()
            showDelete(activity)
        }
    }

    /** Back while photos are being picked ends the picking, and the viewer stays. */
    val pickBackCallback = object : OnBackPressedCallback(false) {
        override fun handleOnBackPressed() = stopPicking()
    }

    /**
     * A photo, or a WebP or PNG that moves, which goes to the page that plays GIFs, since the
     * photo view draws one frame. Issue #49. Whether it moves and which way up it was taken are
     * read off the main thread, as a document's length is, since a provider can be slow to hand
     * over even the first bytes.
     */
    fun showPicture(container: FrameLayout, uri: Uri, name: String, ext: String) {
        host.offMain({ look: PhotoPager.Look ->
            if (look.moves) host.showWeb(container, uri, FileKind.IMAGE_WEB, name, ext)
            else showImage(container, uri, name, ext, look.rotation)
        }) { app -> pictureLook(app.contentResolver, uri, ext) }
    }

    private fun showImage(container: FrameLayout, uri: Uri, name: String, ext: String, rotation: Int) {
        val imageView = photoView(uri, name, rotation) {
            // Some formats decode fine in the WebView even when the region decoder gives up
            lonePhoto = null
            updateRotate()
            container.removeAllViews()
            host.showWeb(container, uri, FileKind.IMAGE_WEB, name, ext)
        }
        lonePhoto = uri to imageView
        container.addView(imageView, MATCH)
        imageView.setImage(ImageSource.uri(uri))
        updateRotate()
    }

    /**
     * The tiling view for the still photo at [uri], turned by [rotation] and by however far the
     * reader has turned it, which calls [failed] when it can't draw it.
     */
    private fun photoView(uri: Uri, name: String, rotation: Int, failed: () -> Unit) = StillPhotoView(activity).apply {
        contentDescription = name
        setBackgroundColor(Color.BLACK)
        setMinimumScaleType(SubsamplingScaleImageView.SCALE_TYPE_CENTER_INSIDE)
        maxScale = 12f
        // The library's own double tap went to a picture pixel a dp, nine times a phone's photo
        // and a small picture not at all, so it goes to twice the fit as a page's does
        setDoubleTapZoomDuration(DOUBLE_TAP_MS)
        addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> fitDoubleTap(this) }
        orientation = rotation
        turnTo(turns[uri.toString()] ?: 0)
        setOnImageEventListener(object : SubsamplingScaleImageView.DefaultOnImageEventListener() {
            override fun onReady() = fitDoubleTap(this@apply)

            override fun onImageLoadError(e: Exception) = failed()
        })
        // A tap hides the title bar and the phone's bars, and the next brings them back. The view
        // takes a tap as a click only once no second tap has followed to make a double tap.
        pictureChrome?.takeTapsOn(this)
    }

    /**
     * The title bar and the phone's bars over a picture, as over a video, which a tap on the
     * picture hides and the next brings back. Issue #71.
     */
    fun floatOverPicture() {
        readoutLift = (host.readout.indicator.layoutParams as ViewGroup.MarginLayoutParams).bottomMargin
        pictureChrome = OverChrome(
            activity, host.nightChrome, host::touchExplorationOn, host::applySystemBarInsets,
            // A folder's photo count keeps clear of the phone's bars at the bottom, which the
            // picture now runs under
            keepClearOf = { clear, _ -> host.readout.place(readoutLift + clear.bottom) },
        ).apply { float() }
    }

    /** The bars back above the picture, for the card that stands in for one whose page has gone. */
    fun landPicture() {
        val chrome = pictureChrome ?: return
        pictureChrome = null
        chrome.land()
        host.readout.place(readoutLift)
    }

    /** The photo on screen and the tiling view drawing it, where one does. */
    private fun stillOnScreen(): Pair<Uri, StillPhotoView>? {
        val pager = photoPager ?: return lonePhoto
        return pager.stillShown?.let { pager.shown to it }
    }

    /** Rotate goes with the tiling view: a picture that moves, or one it can't draw, is drawn by a page. */
    private fun updateRotate() {
        // Not while photos are picked, when the title bar holds only what picks and deletes them
        rotateItem?.isVisible = picked == null && stillOnScreen() != null
    }

    /** The photo on screen a quarter turn on, clockwise, and kept that way for when it is shown again. */
    private fun turnPhoto() {
        val (photo, still) = stillOnScreen() ?: return
        still.turnOn()
        turns[photo.toString()] = still.turn
    }

    /**
     * A photo opened from a folder added in Gander, with the folder's other photos a swipe away.
     * The photo opened shows at once, and the others are put either side once the folder is read.
     */
    fun showPhotos(container: FrameLayout, uri: Uri, name: String, mime: String?) {
        val opened = ChildDoc(DocumentsContract.getDocumentId(uri), name, mime.orEmpty(), 0, 0)
        val pager = PhotoPager(activity, uri, opened, photoHost)
        photoPager = pager
        host.readout.countsPhotos = true
        // The readout counts photos, and has no page to go to
        host.readout.indicator.isClickable = false
        container.addView(pager.view, MATCH)
        val openedIn = activity.intent.getStringExtra(ViewerActivity.EXTRA_FOLDER)
        host.offMain({ found: Pair<List<ChildDoc>, Int>? ->
            photosListed = true
            found?.let { (photos, at) -> pager.fill(photos, at) }
            // No fill names a photo alone in its folder, so its Delete comes in here. Not once
            // the page has gone, taking the folder's photos with it.
            if (pager.view.parent != null) {
                activity.findViewById<MaterialToolbar>(R.id.toolbar).menu.findItem(R.id.action_delete).isVisible = mayTrash(pager.shown)
                // And the photos that were being picked when the viewer was made again
                pickedBefore?.let(::pickPhotos)
            }
            pickedBefore = null
        }) { app -> photosAround(app.contentResolver, uri, Settings.sortOrder(app), openedIn) }
    }

    private val photoHost = object : PhotoPager.Host {
        override fun look(uri: Uri, ext: String, then: (PhotoPager.Look) -> Unit) =
            host.offMain(then) { app -> pictureLook(app.contentResolver, uri, ext) }

        override fun still(uri: Uri, name: String, rotation: Int, failed: () -> Unit) = photoView(uri, name, rotation, failed)

        override fun stillChanged() = updateRotate()

        override fun play(frame: FrameLayout, uri: Uri, name: String, ext: String) =
            host.showWeb(frame, uri, FileKind.IMAGE_WEB, name, ext)

        override fun stopPlaying() = host.dropWeb()

        override fun shown(photo: ChildDoc, uri: Uri, at: Int, of: Int) {
            val toolbar = activity.findViewById<MaterialToolbar>(R.id.toolbar)
            toolbar.title = photo.name
            host.titled()
            val ext = photo.name.substringAfterLast('.', "").lowercase()
            host.pointActionsAt(toolbar, uri, photo.name, ext, photo.mime.ifEmpty { null })
            updateRotate()
            host.readout.pageAt = at + 1
            host.readout.pageTotal = of
            host.readout.setText()
            host.readout.show()
            // One photo left after a delete, which has no count to show
            if (of < 2) host.readout.fader.hideNow()
            // The bar stays given over to picking, and its button says whether this photo is picked
            drawPicking()
        }
    }

    /** Twice the picture as it fits the view now, which changes as the phone turns. */
    private fun fitDoubleTap(view: SubsamplingScaleImageView) {
        if (view.isReady) view.setDoubleTapZoomScale(DOUBLE_TAP_ZOOM * view.minScale)
    }

    /**
     * Delete and picking several, for the photo on show, which a swipe changes. Only among a
     * folder's photos, where photos are gone through one after another to keep or delete.
     */
    fun pointAt(toolbar: MaterialToolbar, uri: Uri) {
        val deletable = photoPager != null && photosListed && mayTrash(uri)
        toolbar.menu.findItem(R.id.action_delete).apply {
            isVisible = deletable
            showDelete(activity)
            setOnMenuItemClickListener {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) askToTrash(uri)
                true
            }
        }
        // And picking several to delete together, where there is more than one
        toolbar.menu.findItem(R.id.action_select).apply {
            isVisible = deletable && (photoPager?.count ?: 0) > 1
            setOnMenuItemClickListener {
                pickPhotos(emptyList())
                true
            }
        }
        toolbar.menu.findItem(R.id.action_pick).setOnMenuItemClickListener {
            pickOrLetGo(uri)
            true
        }
    }
}
