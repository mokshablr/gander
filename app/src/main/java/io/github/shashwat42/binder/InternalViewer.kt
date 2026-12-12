package io.github.shashwat42.binder

/**
 * The viewer as Binder's own screens open it: see [ViewerActivity.INTERNAL_VIEWER]. A class
 * rather than an alias, because an alias takes on the viewer's documentLaunchMode, and a file
 * opened inside Binder belongs in Binder's card in the recent apps screen, not in one of its own.
 */
class InternalViewer : ViewerActivity()
