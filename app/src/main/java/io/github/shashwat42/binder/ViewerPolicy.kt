package io.github.shashwat42.binder

/**
 * The Content Security Policy every viewer page runs under. Two vendored renderers write
 * document text into the page as markup, PPTXjs through jQuery's html() and docx-preview into
 * links and a frame for embedded HTML, so a crafted file's script would otherwise run as the
 * page; this stops it running at all.
 *
 * Script only from Binder's files ('wasm-unsafe-eval' is for pdf.js's image decoders and
 * PostScript functions); inline styles, because every renderer writes style attributes; images,
 * fonts and media from the page's host or from data: and blob:; fetches and workers to the
 * page's host; no frames, plugins, forms or base URL. docx-preview's srcdoc frame inherits this
 * policy, and docx.js sandboxes it besides.
 *
 * Every page carries it in a meta tag, and [DocumentServer] also sends it as a header, the only
 * way it reaches the pdf.js worker. ViewerPolicyTest holds the copies to the same text.
 */
internal object ViewerPolicy {
    const val CSP =
        "default-src 'none'; " +
            "script-src 'self' 'wasm-unsafe-eval'; " +
            "style-src 'self' 'unsafe-inline'; " +
            "img-src 'self' data: blob:; " +
            "font-src 'self' data: blob:; " +
            "media-src 'self' data: blob:; " +
            "connect-src 'self'; " +
            "worker-src 'self'; " +
            "frame-src 'none'; " +
            "object-src 'none'; " +
            "form-action 'none'; " +
            "base-uri 'none'"
}
