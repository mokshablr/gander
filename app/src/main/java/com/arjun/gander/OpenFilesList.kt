package com.arjun.gander

import android.animation.ObjectAnimator
import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Rect
import android.graphics.Typeface
import android.graphics.drawable.Drawable
import android.text.format.DateUtils
import android.view.Gravity
import android.view.LayoutInflater
import android.view.TouchDelegate
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.ImageButton
import android.widget.LinearLayout
import android.widget.PopupWindow
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.content.res.AppCompatResources
import androidx.core.net.toUri
import androidx.core.view.AccessibilityDelegateCompat
import androidx.core.view.ViewCompat
import androidx.core.view.accessibility.AccessibilityNodeInfoCompat
import androidx.core.view.children
import androidx.core.view.updatePaddingRelative
import androidx.core.widget.TextViewCompat
import com.google.android.material.appbar.MaterialToolbar
import com.google.android.material.color.MaterialColors

/**
 * The list that drops down from the file's name in the title bar: the files open now, the recent
 * ones to open beside them, and the way to the rest. Issue #110. A small arrow after the name is the
 * only sign of it, with one file open or five.
 */
internal class OpenFilesList(
    private val activity: AppCompatActivity,
    private val night: NightChrome,
    /** Whether the title bar is given over to something other than the file, and its name with it. */
    private val barTaken: () -> Boolean,
) {
    private val toolbar: MaterialToolbar = activity.findViewById(R.id.toolbar)
    private val density = activity.resources.displayMetrics.density

    /** The toolbar's own, which it makes for its first title. */
    private var name: TextView? = null
    private val arrow: Drawable = checkNotNull(AppCompatResources.getDrawable(activity, R.drawable.ic_name_arrow)).mutate()

    /** Read by tests. */
    internal var popup: PopupWindow? = null
        private set

    /** Makes the name in the title bar, once it has one, the way in to the list. */
    fun attach() {
        val title = toolbar.children.filterIsInstance<TextView>().firstOrNull { it.text == toolbar.title } ?: return
        name = title
        title.compoundDrawablePadding = px(2)
        TextViewCompat.setCompoundDrawableTintList(
            title, ColorStateList.valueOf(colour(activity, com.google.android.material.R.attr.colorOnSurfaceVariant))
        )
        title.setOnClickListener { open() }
        ViewCompat.setAccessibilityDelegate(title, object : AccessibilityDelegateCompat() {
            override fun onInitializeAccessibilityNodeInfo(host: View, info: AccessibilityNodeInfoCompat) {
                super.onInitializeAccessibilityNodeInfo(host, info)
                if (host.isClickable) info.className = Button::class.java.name
            }
        })
        // The name is a line of text high, and a finger wants the height of the bar
        toolbar.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> widenTouch() }
        title.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> widenTouch() }
        refresh()
    }

    private fun widenTouch() {
        val title = name ?: return
        val spare = ((px(48) - title.width) / 2).coerceAtLeast(0)
        toolbar.touchDelegate = TouchDelegate(
            Rect(title.left - spare, toolbar.paddingTop, title.right + spare, toolbar.height), title
        )
    }

    /**
     * What the name says to a screen reader, which is where the number of open files is told. Asked for
     * by whatever sets the title: a listener on its text would have Android hold that as text to edit,
     * which the accessibility checks fail for having a description.
     */
    fun refresh() {
        val title = name ?: return
        val taken = barTaken()
        title.setCompoundDrawablesRelativeWithIntrinsicBounds(null, null, if (taken) null else arrow, null)
        title.isClickable = !taken
        val files = if (taken) 0 else OpenFiles.all(activity).size
        title.contentDescription = when {
            taken -> null
            files > 1 -> activity.resources.getQuantityString(R.plurals.name_files_open, files, title.text, files)
            else -> activity.getString(R.string.name_open_another, title.text)
        }
    }

    fun open() {
        if (popup != null || activity.isFinishing) return
        val context = night.dialogs
        val view = LayoutInflater.from(context).inflate(R.layout.open_files, activity.findViewById(R.id.root), false)
        // Its corners cut the highlight of a row at the foot
        view.clipToOutline = true
        ViewCompat.setAccessibilityPaneTitle(view, activity.getString(R.string.open_files))
        fill(view)
        val width = (toolbar.width - toolbar.paddingLeft - toolbar.paddingRight - px(2 * SIDE)).coerceAtMost(px(MOST_WIDE))
        popup = PopupWindow(view, width, ViewGroup.LayoutParams.WRAP_CONTENT, true).apply {
            // The list's own again, which is what the shadow falls from
            setBackgroundDrawable(AppCompatResources.getDrawable(context, R.drawable.open_files_bg))
            elevation = px(8).toFloat()
            inputMethodMode = PopupWindow.INPUT_METHOD_NOT_NEEDED
            height = heightOf(view, width)
            setOnDismissListener {
                popup = null
                turn(up = false)
                refresh()
            }
            val rtl = toolbar.layoutDirection == View.LAYOUT_DIRECTION_RTL
            val x = if (rtl) -(toolbar.paddingRight + px(SIDE)) else toolbar.paddingLeft + px(SIDE)
            showAsDropDown(toolbar, x, 0, Gravity.TOP or Gravity.START)
        }
        turn(up = true)
    }

    fun dismiss() {
        popup?.dismiss()
    }

    private fun PopupWindow.heightOf(view: View, width: Int): Int {
        view.measure(
            View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY),
            View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED)
        )
        return view.measuredHeight.coerceAtMost(getMaxAvailableHeight(toolbar) - px(SIDE))
    }

    private fun turn(up: Boolean) {
        ObjectAnimator.ofInt(arrow, "level", if (up) FULL_TURN else 0).setDuration(TURN_MS).start()
    }

    private fun fill(view: View) {
        val rows = view.findViewById<LinearLayout>(R.id.openFilesRows)
        rows.removeAllViews()
        val inflater = LayoutInflater.from(view.context)
        val files = OpenFiles.all(activity)
        val several = files.size > 1
        if (several) {
            heading(inflater, rows, R.string.open_now)
            val alike = files.groupingBy { it.name }.eachCount()
            files.forEach { file ->
                val folder = file.folder.takeIf { alike.getValue(file.name) > 1 }
                addOpen(inflater, rows, file, folder)
            }
        }
        val recents = Recents.all(activity)
            .filter { !OpenFiles.isOpen(activity, it.uri.toUri(), files) }
            .take(if (several) FEWER_RECENTS else RECENTS)
        if (recents.isNotEmpty()) heading(inflater, rows, R.string.open_another_file)
        recents.forEach { recent ->
            val ago = DateUtils.getRelativeTimeSpanString(recent.time).toString()
            row(inflater, rows, recent.name, ago).setOnClickListener {
                dismiss()
                val place = activity.intent.getBundleExtra(MainActivity.EXTRA_PLACE)
                OpenFiles.open(activity, recent.uri.toUri(), null, place)
            }
        }
        rows.visibility = if (several || recents.isNotEmpty()) View.VISIBLE else View.GONE
        view.findViewById<View>(R.id.openFilesDivider).visibility = rows.visibility
        view.findViewById<View>(R.id.browseFiles).setOnClickListener {
            dismiss()
            OpenFiles.browse(activity)
        }
        view.findViewById<View>(R.id.closeAll).apply {
            visibility = if (several) View.VISIBLE else View.GONE
            setOnClickListener {
                dismiss()
                OpenFiles.closeAll(activity)
            }
        }
    }

    private fun addOpen(inflater: LayoutInflater, rows: LinearLayout, file: OpenFiles.OpenFile, folder: String?) {
        val line = inflater.inflate(R.layout.row_open_file, rows, false) as LinearLayout
        val current = file.id == activity.taskId
        val item = row(inflater, line, file.name, folder, at = 1)
        item.layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        // In line with the recent files' rows, which have no mark before them
        item.updatePaddingRelative(start = item.paddingStart - line.findViewById<View>(R.id.openFileMark).layoutParams.width)
        item.isSelected = current
        if (current) item.findViewById<TextView>(R.id.title).apply { setTypeface(typeface, Typeface.BOLD) }
        line.findViewById<View>(R.id.openFileMark).visibility = if (current) View.VISIBLE else View.INVISIBLE
        item.setOnClickListener {
            dismiss()
            if (!current) OpenFiles.bringForward(activity, file)
        }
        line.findViewById<ImageButton>(R.id.openFileClose).apply {
            contentDescription = activity.getString(R.string.close_file, file.name)
            setOnClickListener {
                OpenFiles.close(activity, file)
                val view = popup?.contentView
                if (current || view == null || OpenFiles.all(activity).size < 2) return@setOnClickListener dismiss()
                fill(view)
                popup?.apply { update(width, heightOf(view, width)) }
            }
        }
        rows.addView(line)
    }

    private fun heading(inflater: LayoutInflater, rows: LinearLayout, title: Int) {
        val heading = inflater.inflate(R.layout.row_header, rows, false)
        heading.findViewById<TextView>(R.id.headerText).setText(title)
        ViewCompat.setAccessibilityHeading(heading.findViewById(R.id.headerText), true)
        rows.addView(heading)
    }

    /** A file's row as Gander's own list draws it, with its badge. */
    private fun row(inflater: LayoutInflater, into: LinearLayout, name: String, below: String?, at: Int = -1): View {
        val (badge, colour) = badgeFor(name, null)
        val row = inflater.inflate(R.layout.row_item, into, false)
        row.findViewById<TextView>(R.id.badge).apply {
            text = badge
            background.mutate().setTint(colour)
        }
        row.findViewById<TextView>(R.id.title).text = name
        row.findViewById<TextView>(R.id.subtitle).apply {
            text = below
            visibility = if (below == null) View.GONE else View.VISIBLE
        }
        row.contentDescription = listOfNotNull(name, badge, below).joinToString(", ")
        into.addView(row, at)
        return row
    }

    private fun colour(context: Context, attr: Int) = MaterialColors.getColor(context, attr, "OpenFilesList")

    private fun px(dp: Int) = (dp * density).toInt()

    private companion object {
        /** How far the list stands in from the sides of the screen, and the widest it gets, in dp. */
        const val SIDE = 8
        const val MOST_WIDE = 480

        /** How many recent files it offers, and with several files open above them. */
        const val RECENTS = 4
        const val FEWER_RECENTS = 3

        const val FULL_TURN = 10_000
        const val TURN_MS = 150L
    }
}
