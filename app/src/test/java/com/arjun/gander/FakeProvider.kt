package com.arjun.gander

import android.content.ContentProvider
import android.content.ContentValues
import android.net.Uri

/**
 * What every stand-in provider here says to the calls Android has a provider answer and Gander never
 * makes: it adds no rows, changes none and deletes none.
 */
internal abstract class FakeProvider : ContentProvider() {
    override fun onCreate() = true
    override fun insert(uri: Uri, values: ContentValues?): Uri? = null
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?) = 0
    override fun update(
        uri: Uri,
        values: ContentValues?,
        selection: String?,
        selectionArgs: Array<out String>?
    ) = 0
}
