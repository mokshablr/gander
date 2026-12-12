package io.github.shashwat42.binder

import android.net.Uri

/**
 * What a tapped link in a document may lead to once the reader says so, issue #91: a website,
 * an email address or a phone number, which the phone's browser, mail app or dialer opens.
 * Anything else, such as an intent: or a file: address, goes nowhere, as every link did before.
 */
private val OFFERED_SCHEMES = setOf("http", "https", "mailto", "tel")

/**
 * The address of a link the reader tapped, to be offered to them, or null where nothing is to
 * be offered: a navigation the page made by itself, one inside a frame, or one to an address
 * no other app should be handed.
 *
 * Only a tap counts, which is what keeps this from being a way out for a document: opening
 * another app is loud, it comes to the front in front of the reader, and here it also waits
 * for them to say Open with the whole address before them. A page cannot run a document's
 * script, so the gesture is a second wall, not the first.
 */
internal fun addressToOffer(url: Uri, forMainFrame: Boolean, gesture: Boolean): Uri? {
    if (!forMainFrame || !gesture) return null
    val scheme = url.scheme?.lowercase() ?: return null
    if (scheme !in OFFERED_SCHEMES) return null
    val web = scheme == "http" || scheme == "https"
    // A website needs a host, and Binder's own is no website: only its pages are opened, and
    // those in the viewer itself, before this is asked
    if (web && (url.host.isNullOrEmpty() || url.host.equals(ASSET_HOST, ignoreCase = true))) return null
    // An email address or phone number needs something after the scheme
    if (!web && url.schemeSpecificPart.isNullOrBlank()) return null
    return url
}
