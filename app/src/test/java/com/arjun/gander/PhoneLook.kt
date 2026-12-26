package com.arjun.gander

import android.content.Context
import android.content.res.Configuration
import android.view.View
import android.widget.TextView
import androidx.appcompat.view.ContextThemeWrapper
import androidx.core.graphics.Insets
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.children
import com.google.android.material.appbar.MaterialToolbar

internal val statusBar = Insets.of(0, 63, 0, 0)
internal val navigationBar = Insets.of(0, 0, 0, 126)

/**
 * The phone's bars, shown or hidden: where they can be stays the same either way. What takes a
 * tap is the status bar, and the navigation bar only when it has [buttons]: the handle of
 * gesture navigation takes swipes, and taps under it reach the app.
 */
internal fun phoneBars(shown: Boolean = true, buttons: Boolean = false): WindowInsetsCompat {
    val tappable = if (buttons) Insets.add(statusBar, navigationBar) else statusBar
    return WindowInsetsCompat.Builder()
        .setInsets(WindowInsetsCompat.Type.statusBars(), if (shown) statusBar else Insets.NONE)
        .setInsets(WindowInsetsCompat.Type.navigationBars(), if (shown) navigationBar else Insets.NONE)
        .setInsets(WindowInsetsCompat.Type.tappableElement(), if (shown) tappable else Insets.NONE)
        .setInsetsIgnoringVisibility(WindowInsetsCompat.Type.statusBars(), statusBar)
        .setInsetsIgnoringVisibility(WindowInsetsCompat.Type.navigationBars(), navigationBar)
        .setInsetsIgnoringVisibility(WindowInsetsCompat.Type.tappableElement(), tappable)
        .setVisible(WindowInsetsCompat.Type.systemBars(), shown)
        .build()
}

internal fun View.padding() = listOf(paddingLeft, paddingTop, paddingRight, paddingBottom)

/** The app's colours as a phone set to dark has them. */
internal fun Context.atNight(): Context {
    val conf = Configuration(resources.configuration)
    conf.uiMode = (conf.uiMode and Configuration.UI_MODE_NIGHT_MASK.inv()) or
        Configuration.UI_MODE_NIGHT_YES
    return createConfigurationContext(conf)
}

/** The colour [themed] gives android:textColorPrimary. */
internal fun textColour(themed: Context): Int {
    val values = themed.obtainStyledAttributes(intArrayOf(android.R.attr.textColorPrimary))
    try {
        return values.getColorStateList(0)!!.defaultColor
    } finally {
        values.recycle()
    }
}

/**
 * Text as a phone set to dark draws it. Not gander_on_surface: Material's night theme names
 * its own grey for android:textColorPrimary rather than pointing it at the role, so that is
 * what the toolbar's title and the search box already show on a dark phone.
 */
internal fun Context.nightText(): Int = textColour(ContextThemeWrapper(atNight(), R.style.Theme_Gander))

internal fun MaterialToolbar.titleColour(): Int =
    children.filterIsInstance<TextView>().first { it.text == title }.currentTextColor
