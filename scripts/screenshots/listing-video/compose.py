#!/usr/bin/env python3
"""Composite the drawn layer with the recorded takes and encode the two deliverables.

    python3 compose.py --takes DIR   # a directory of the four real takes

**Three layers per footage frame, and no blend modes anywhere.**

    1. the drawn plate, opaque, with a dark rounded seat where the take goes
    2. the take, masked to that same rounded rect, its opacity following the dissolve
    3. an `over` plate, transparent, for the one thing that sits above a take

Order matters and the first attempt got it backwards. Punching a transparent hole in the
plate and sliding footage underneath looks like the obvious design and fails twice: Chrome
composites the page onto an opaque body background so the hole comes back solid, and a
dissolving plate carries `opacity < 1`, which creates a stacking context and confines
`mix-blend-mode: destination-out` to that plate instead of erasing the frame beneath it. The
take would have snapped in at full opacity inside a soft cut. Putting the take on top
instead makes the cross-fade fall out of its own opacity for free.

`over` is almost always empty. B3's magnified fragment is the only element in the film that
has to be drawn above a take, and it comes from `layers.py`'s manifest as HTML.

**The fragment's content is a still, not per-frame footage.** It appears only after B3's
scroll has settled, so one frame carries it: `proof.png`, made by `shoot.py --proof`.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tempfile

import audit
import layers
import style as S
from layers import frame, frame_div
from timeline import DISSOLVE_IN, FPS, LIFT_TAIL_FADE, Timeline, frames

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HERE = pathlib.Path(__file__).parent
OUT = HERE / "out"
CLIPS = ("a3_open", "b2_walkout", "b3_appinfo", "c2_night")
SEAT_RADIUS = 28


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"failed: {' '.join(cmd[:6])}...\n{r.stderr[-2000:]}")
    return r


def chrome(src: pathlib.Path, out: pathlib.Path, w: int, h: int, *flags: str) -> None:
    """A page drawn to a picture, given long enough to fetch its font."""
    _run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
          "--force-device-scale-factor=1", "--virtual-time-budget=30000", *flags,
          f"--window-size={w},{h}", f"--screenshot={out}", f"file://{src}"])


def check_takes(d: pathlib.Path) -> dict[str, pathlib.Path]:
    """Every clip present, at the right duration, at the device's aspect."""
    tl = Timeline()
    found = {}
    problems = []
    for clip in CLIPS:
        p = d / f"{clip}.mp4"
        if not p.exists():
            problems.append(f"{clip}.mp4 is missing")
            continue
        beat = next(b for b in tl.beats if b.footage == clip)
        r = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                  "-show_entries", "stream=nb_read_frames,width,height",
                  "-of", "csv=p=0:s=,", str(p)]).stdout.strip().split(",")
        w, h, n = int(r[0]), int(r[1]), int(r[2])
        want = round(beat.dur * FPS)
        if abs(n - want) > 1:
            problems.append(f"{clip}: {n} frames, its beat needs {want} "
                            f"({beat.dur:.3f}s at {FPS} fps)")
        if abs(w / h - layers.DEV_W / layers.DEV_H) > 0.02:
            problems.append(f"{clip}: {w}x{h} does not match the seat's "
                            f"{layers.DEV_W}x{layers.DEV_H} aspect")
        found[clip] = p
    if problems:
        sys.exit("takes are not usable:\n  " + "\n  ".join(problems))
    return found

def render_plates(tl: Timeline, work: pathlib.Path) -> tuple[pathlib.Path, dict]:
    """Every distinct drawn frame, plus the transparent `over` plates that need one.

    Deduplicated by the HTML that produced it, which is exact: identical markup renders
    identically. Frames are named by that hash and cached, so re-encoding costs seconds.
    """
    uniq = OUT / "uniq-c"
    uniq.mkdir(parents=True, exist_ok=True)

    # **Two caches, keyed independently.** Keying the over-plate by the *plate's* hash looks
    # like a harmless shortcut and is a real bug: B2 and B3 draw byte-identical plates, both
    # being ground plus the empty seat, because B3's fragment lives in the over layer. They
    # therefore collided, one over-plate survived for both, and B3's fragment was painted
    # across every frame of B2.
    # Hashes first, HTML later. Holding every distinct frame's markup costs tens of
    # megabytes for no reason: a dissolve frame carries two full plates, and the machine this
    # runs on has had the job killed for memory once already. The markup for the handful that
    # actually need rendering is cheap to rebuild on demand.
    owner: list[tuple[str, str | None]] = []
    first_t: dict[str, float] = {}
    over_first_t: dict[str, float] = {}
    for i in range(tl.total_frames):
        t = i / FPS
        pk = hashlib.sha1(frame_div(tl, t, placeholder=False).encode()).hexdigest()[:16]
        first_t.setdefault(pk, t)
        _, manifest = frame(tl, t, placeholder=False)
        oh = manifest[0][5] if manifest and manifest[0][5] else ""
        ok = None
        if oh:
            ok = hashlib.sha1(oh.encode()).hexdigest()[:16]
            over_first_t.setdefault(ok, t)
        owner.append((pk, ok))

    distinct = sorted(first_t)
    over_keys = sorted(over_first_t)
    todo = [h for h in distinct if not (uniq / f"plate-{h}.png").exists()]
    live = {f"plate-{h}" for h in distinct} | {f"over-{h}" for h in over_keys}
    for q in uniq.glob("*.png"):
        if q.stem not in live:
            q.unlink()
    print(f"{tl.total_frames} frames, {len(distinct)} plates ({len(todo)} to render), "
          f"{len(over_keys)} over-plates")

    # Four, not eight. Chrome holds the whole strip as a bitmap, so eight 1920-wide frames
    # is a 15,360 x 1080 surface and about 66 MB of peak; four halves it. This job has been
    # killed for memory on this machine once already.
    PER = 4
    for k in range(0, len(todo), PER):
        chunk = todo[k:k + PER]
        page = S.head() + "".join(
            f'<div style="position:absolute;left:{j * S.W}px;top:0;width:{S.W}px;'
            f'height:{S.H}px;overflow:hidden">'
            f'{frame_div(tl, first_t[h], placeholder=False)}</div>'
            for j, h in enumerate(chunk)) + "</body></html>"
        src, png = work / f"p{k}.html", work / f"p{k}.png"
        src.write_text(page)
        chrome(src, png, S.W * len(chunk), S.H)
        for j, h in enumerate(chunk):
            _run(["magick", str(png), "-crop", f"{S.W}x{S.H}+{j * S.W}+0", "+repage",
                  str(uniq / f"plate-{h}.png")])
        print(f"  {min(k + PER, len(todo))}/{len(todo)}")

    # The `over` plates, transparent, only for the frames that carry one.
    need_over = [h for h in over_keys if not (uniq / f"over-{h}.png").exists()]
    for k in range(0, len(need_over), PER):
        chunk = need_over[k:k + PER]
        # alpha=True: without it the body background makes this plate opaque and it paints
        # over the whole frame. See style.head.
        page = S.head(alpha=True) + "".join(
            f'<div style="position:absolute;left:{j * S.W}px;top:0;width:{S.W}px;'
            f'height:{S.H}px;overflow:hidden">'
            f'{frame(tl, over_first_t[h], placeholder=False)[1][0][5]}'
            f'<div style="position:absolute;inset:0;pointer-events:none;'
            f'background:{S.VIGNETTE}"></div></div>'
            for j, h in enumerate(chunk)) + "</body></html>"
        src, png = work / f"o{k}.html", work / f"o{k}.png"
        src.write_text(page)
        chrome(src, png, S.W * len(chunk), S.H, "--default-background-color=00000000")
        for j, h in enumerate(chunk):
            _run(["magick", str(png), "-crop", f"{S.W}x{S.H}+{j * S.W}+0", "+repage",
                  str(uniq / f"over-{h}.png")])
    if need_over:
        print(f"  rendered {len(need_over)} over-plates")
    return uniq, {"owner": owner}


def composite(tl: Timeline, takes: dict, uniq: pathlib.Path, meta: dict,
              work: pathlib.Path) -> pathlib.Path:
    """One PNG per frame: plate, then the take on top, then the over plate.

    Done in-process with Pillow: a `magick` process per footage frame ran out of memory.
    """
    from PIL import Image, ImageDraw

    seq = OUT / "seq-c"
    if seq.exists():
        shutil.rmtree(seq)
    seq.mkdir(parents=True)

    # The seat's rounded-rect alpha, built once.
    mask = Image.new("L", (layers.DEV_W, layers.DEV_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, layers.DEV_W - 1, layers.DEV_H - 1], radius=SEAT_RADIUS, fill=255)

    # Every take decoded once, to stills. Pulling frames with `ffmpeg select=eq(n,X)`
    # re-decodes from frame zero each time: quadratic in the take's length for linear work.
    stills = {}
    for clip, src in takes.items():
        d = work / clip
        d.mkdir()
        _run(["ffmpeg", "-y", "-i", str(src), "-vf", f"scale={layers.DEV_W}:{layers.DEV_H}",
              "-start_number", "0", str(d / "%05d.png")])
        stills[clip] = d
        print(f"  decoded {clip}: {len(list(d.glob('*.png')))} frames")

    # **The seat's position comes from the manifest, per frame, not from layers.DEV_X.** The
    # device is centred while it is alone in the frame and slides right as the proof lifts out
    # of it, so a constant would paste every take in the wrong place for most of the lift.
    # This is what the manifest was for.
    take_frame = {}
    for b in tl.beats:
        if b.footage:
            for i in range(frames(b.start), frames(b.end)):
                _, mf = frame(tl, i / FPS, placeholder=False)
                take_frame[i] = (b.footage, i - frames(b.start), b, mf[0][1], mf[0][2])

    over_cache: dict[str, object] = {}
    for i, (pk, ok) in enumerate(meta["owner"]):
        plate_path = uniq / f"plate-{pk}.png"
        dst = seq / f"{i:05d}.png"
        if i not in take_frame:
            dst.symlink_to(plate_path)
            continue

        clip, fi, beat, sx, sy = take_frame[i]
        still_path = stills[clip] / f"{fi:05d}.png"
        if not still_path.exists():
            sys.exit(f"{clip} has no frame {fi}; check_takes should have caught this")

        frame_img = Image.open(plate_path).convert("RGB")
        take = Image.open(still_path).convert("RGB")
        # Opacity follows the dissolve into this beat, so the take crosses in with the plate
        # rather than snapping to full inside a soft cut.
        n = DISSOLVE_IN.get(beat.tag, 0)
        op = min(1.0, (i - frames(beat.start) + 1) / n) if n else 1.0
        m = mask if op >= 1.0 else mask.point(lambda v, o=op: int(v * o))
        frame_img.paste(take, (sx, sy), m)

        if ok:
            if ok not in over_cache:
                over_cache.clear()      # one at a time; these are 8 MB each
                over_cache[ok] = Image.open(uniq / f"over-{ok}.png").convert("RGBA")
            ov = over_cache[ok]
            frame_img.paste(ov, (0, 0), ov)

        frame_img.save(dst, compress_level=1)
        if i % 200 == 0:
            print(f"  composited {i}/{tl.total_frames}", flush=True)
    return seq


def encode(tl: Timeline, seq: pathlib.Path) -> None:
    """The master and the lift, from a frame sequence of the whole film."""
    # Names carry the duration and the duration is derived, never typed. They were
    # hardcoded "28s" and "12s", which survived the retime to 30 s and would have put a file
    # called gander-listing-28s.mp4 in front of someone as a 30-second film.
    lo, hi = frames(tl.lift[0]), frames(tl.lift[1])
    lift_secs = (hi - lo) / FPS + LIFT_TAIL_FADE
    for old in OUT.glob("gander-*.mp4"):
        old.unlink()
    for label, a, b, fade in (
            (f"gander-listing-{tl.duration:g}s", 0, tl.total_frames, 0.0),
            (f"gander-permissions-{lift_secs:g}s", lo, hi, LIFT_TAIL_FADE)):
        n = b - a
        # -frames:v caps the OUTPUT, so it has to account for the frames tpad appends.
        # Leaving it at n truncates the fade back off again and silently delivers 12.000 s,
        # which is exactly what the first two encodes did.
        n_out = n + round(fade * FPS)
        vf = ["format=yuv420p"]
        if fade:
            # The fade is **appended**, not cut out of the content. The clip promises
            # frames [lift) *plus* a tail fade, so the clip is 12.25 s of which the first 12
            # are the film's own frames. Fading the last 0.25 s of the 720 instead would
            # deliver 12.00 s and quietly dim the end of B4's payoff card, which is the frame
            # tweet 1 autoplays to. tpad clones the final frame, which is already static, so
            # nothing is invented.
            vf = [f"tpad=stop_mode=clone:stop_duration={fade:.3f}",
                  f"fade=t=out:st={n / FPS:.3f}:d={fade:.3f}"] + vf
        out = OUT / f"{label}.mp4"
        _run(["ffmpeg", "-y", "-framerate", str(FPS), "-start_number", str(a),
              "-i", str(seq / "%05d.png"), "-frames:v", str(n_out), "-vf", ",".join(vf),
              "-fps_mode", "cfr", "-r", str(FPS), "-c:v", "libx264", "-preset", "slow",
              "-crf", "16", "-movflags", "+faststart", "-an", str(out)])
        print(f"  {out.name}  {n_out} frames, {n_out / FPS:.3f}s, "
              f"{out.stat().st_size / 1e6:.1f} MB")


def audit_gate() -> bool:
    """True if anything in the film would be upscaled. Printed in full, then refused."""
    bad = [n for n, src, shown, sc, _t in audit.rows()
           if src == "MISSING" or sc > audit.LIMIT]
    if not bad:
        print("audit ok: nothing in the film is upscaled")
        return False
    print("\nRefusing to build a deliverable. These would be upscaled:")
    for n, src, shown, sc, is_type in audit.rows():
        if src == "MISSING" or sc > audit.LIMIT:
            print(f"  {n:<34} {src:>14} shown at {shown} "
                  f"({sc:.2f}x{' on TYPE' if is_type else ''})")
    print(f"\nThe proof needs an App info capture about {audit.needed_source_width()}px "
          "wide.\nRun shoot.py --proof. Fix the source, not the layout.")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--takes", metavar="DIR", required=True,
                    help="directory holding the four real takes")
    args = ap.parse_args()

    src = pathlib.Path(args.takes)
    if not src.exists():
        sys.exit(f"no takes at {src}")

    tl = Timeline()
    takes = check_takes(src)
    print(f"takes ok: {', '.join(takes)}")
    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td)
        # Refused rather than warned about, because a warning in a long log is how a soft
        # render reaches a store listing.
        if audit_gate():
            return 1
        uniq, meta = render_plates(tl, work)
        seq = composite(tl, takes, uniq, meta, work)
        encode(tl, seq)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
