#!/usr/bin/env python3
"""Export Binder's approved PNG into Android, store, web and press assets.

Requires Pillow, pycairo and PyGObject/librsvg (the latter two render the existing
wordmark outlines). Color art is never retraced or redrawn. SVG exports are
convenience wrappers around PNGs; only the standalone wordmark remains vector.
"""
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET

import cairo
import gi
from PIL import Image, ImageDraw, ImageFont

gi.require_version('Rsvg', '2.0')
from gi.repository import Rsvg

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / 'docs/branding'
DRAWABLE = ROOT / 'app/src/main/res/drawable'
BITMAPS = ROOT / 'app/src/main/res/drawable-nodpi'
PRESS = ROOT / 'docs/press/assets'
BLUE = '#0861BD'
PALE = '#C8E2FF'
RESAMPLE = Image.Resampling.LANCZOS


def render(svg, path, width, height):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    rect = Rsvg.Rectangle()
    rect.x, rect.y, rect.width, rect.height = 0, 0, width, height
    Rsvg.Handle.new_from_data(svg.encode()).render_document(cairo.Context(surface), rect)
    surface.write_to_png(str(path))


def wrapper(name, png, width, height):
    (BRAND / (name + '.svg')).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<image href="{png}" width="{width}" height="{height}"/></svg>\n')


def background(size, color, circle=False):
    image = Image.new('RGBA', (size, size))
    # Render the mask above the output resolution for smooth edges.
    mask = Image.new('L', (size * 3, size * 3))
    draw = ImageDraw.Draw(mask)
    if circle:
        draw.ellipse((0, 0, size * 3 - 1, size * 3 - 1), fill=255)
    else:
        draw.rounded_rectangle((0, 0, size * 3 - 1, size * 3 - 1), radius=size * .2 * 3, fill=255)
    image.paste(Image.new('RGBA', image.size, color), (0, 0), mask.resize(image.size, RESAMPLE))
    return image


def place(canvas, art, fraction=1):
    size = round(canvas.width * fraction)
    tile = art.resize((size, size), RESAMPLE)
    canvas.alpha_composite(tile, ((canvas.width - size) // 2, (canvas.height - size) // 2))
    return canvas


def bitmap_resource(name, source):
    source.save(BITMAPS / (name + '.png'))


def bitmap_xml(resource):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Generated from the approved PNG by scripts/make-brand-assets.py. -->
<bitmap xmlns:android="http://schemas.android.com/apk/res/android"
    android:src="@drawable/{resource}" android:gravity="fill" android:filter="true" />
'''


def ink_mask(master):
    """Retain blue outlines/details and the navy goose; white paper becomes negative space."""
    pixels = master.load()
    mask = set()
    for y in range(master.height):
        for x in range(master.width):
            r, g, b, a = pixels[x, y]
            pale_detail = .30 * master.width < x < .78 * master.width and y > .60 * master.height and b - r > 25 and b - g > 15
            if a >= 160 and ((r < 110 and 45 < g < 170 and b > 130) or (r < 85 and g < 105 and b < 145) or pale_detail):
                mask.add((x, y))
    # Discard isolated edge speckles without changing the approved color PNG.
    components = runpy.run_path(str(ROOT / 'scripts/trace-brand-reference.py'))['components']
    mask = components(mask, master.width, master.height, minimum=30)
    result = Image.new('L', master.size)
    for point in mask:
        result.putpixel(point, 255)
    return result


def main():
    BITMAPS.mkdir(exist_ok=True)
    master = Image.open(BRAND / 'binder-master.png').convert('RGBA')
    if master.width != master.height:
        raise ValueError('Approved source must have a square canvas; do not stretch artwork.')
    mask = ink_mask(master)
    mono = Image.new('RGBA', master.size, 'white')
    mono.putalpha(mask)
    blue_ink = Image.new('RGBA', master.size, BLUE)
    blue_ink.putalpha(mask)
    blue_ink.save(BRAND / 'binder-monochrome.png')

    # The entire approved square maps to the central 72 of Android's 108 units.
    foreground = place(Image.new('RGBA', (432, 432)), master, 72 / 108)
    monochrome = place(Image.new('RGBA', (432, 432)), mono, 72 / 108)
    bitmap_resource('binder_launcher_color', foreground)
    bitmap_resource('binder_launcher_ink', monochrome)
    bounds = mask.getbbox()
    notification = Image.new('RGBA', (96, 96))
    cropped = mono.crop(bounds)
    cropped.thumbnail((88, 88), RESAMPLE)
    notification.alpha_composite(cropped, ((96 - cropped.width) // 2, (96 - cropped.height) // 2))
    bitmap_resource('binder_notification_ink', notification)
    for xml, resource in [('ic_launcher_foreground', 'binder_launcher_color'),
                          ('ic_launcher_monochrome', 'binder_launcher_ink'),
                          ('ic_notification', 'binder_notification_ink')]:
        (DRAWABLE / (xml + '.xml')).write_text(bitmap_xml(resource))

    primary = place(background(512, BLUE), master)
    primary.save(BRAND / 'binder-icon.png')
    launcher = place(background(512, '#FFFFFF', circle=True), master, .94)
    launcher.save(BRAND / 'binder-launcher.png')
    themed = place(background(512, PALE), blue_ink)
    themed.save(BRAND / 'binder-themed.png')
    for name, circle in [('circle', True), ('squircle', False)]:
        place(background(512, BLUE, circle), master).save(BRAND / f'binder-android-{name}.png')
    primary.save(ROOT / 'fastlane/metadata/android/en-US/images/icon.png')
    primary.save(PRESS / 'binder-icon-512.png')
    social = Image.new('RGBA', (1280, 640), '#F5F8FC')
    social.alpha_composite(primary.resize((390, 390), RESAMPLE), (70, 125))
    lettering = (BRAND / 'binder-wordmark.svg').read_text()
    render(lettering, BRAND / 'binder-wordmark.png', 650, 177)
    social.alpha_composite(Image.open(BRAND / 'binder-wordmark.png').convert('RGBA'), (535, 200))
    ImageDraw.Draw(social).text((540, 405), 'Offline Android file viewer', fill=BLUE,
                               font=ImageFont.load_default(size=32))
    social.save(ROOT / 'docs/social-preview.png')

    # Keep the accepted letter outlines, replacing only the adjacent logo symbol.
    wordmark = (BRAND / 'binder-wordmark.svg').read_text()
    render(wordmark, BRAND / 'binder-wordmark.png', 700, 191)
    lockup = Image.new('RGBA', (1024, 300))
    symbol = master.crop(master.getchannel('A').point(lambda a: 255 if a > 200 else 0).getbbox())
    symbol.thumbnail((230, 270), RESAMPLE)
    lockup.alpha_composite(symbol, ((240 - symbol.width) // 2, (300 - symbol.height) // 2))
    lockup.alpha_composite(Image.open(BRAND / 'binder-wordmark.png').convert('RGBA'), (290, 55))
    lockup.save(BRAND / 'binder-lockup.png')
    lockup.save(PRESS / 'binder-lockup.png')
    master.save(PRESS / 'binder-logo-transparent.png')
    inverse = Image.new('RGBA', lockup.size)
    inverse.alpha_composite(symbol, ((240 - symbol.width) // 2, (300 - symbol.height) // 2))
    render(wordmark.replace(BLUE, '#FFFFFF'), BRAND / 'binder-wordmark-inverse.png', 700, 191)
    inverse.alpha_composite(Image.open(BRAND / 'binder-wordmark-inverse.png').convert('RGBA'), (290, 55))
    inverse.save(BRAND / 'binder-lockup-inverse.png')
    inverse.save(PRESS / 'binder-lockup-inverse.png')
    for inverse in (False, True):
        name = 'binder-wordmark-inverse' if inverse else 'binder-wordmark'
        svg = wordmark.replace(BLUE, '#FFFFFF') if inverse else wordmark
        (PRESS / (name + '.svg')).write_text(svg)
        render(svg, PRESS / (name + '-1200.png'), 1200, 327)

    for name in ['binder-icon', 'binder-launcher', 'binder-themed', 'binder-lockup', 'binder-monochrome',
                 'binder-android-circle', 'binder-android-squircle', 'binder-lockup-inverse']:
        with Image.open(BRAND / (name + '.png')) as image:
            wrapper(name, name + '.png', *image.size)
    board = Image.new('RGBA', (1536, 1024), '#F5F8FC')
    for name, box in [('binder-icon', (55, 100, 760, 805)), ('binder-launcher', (850, 100, 1130, 380)),
                      ('binder-themed', (1190, 100, 1470, 380)), ('binder-lockup', (830, 540, 1485, 732))]:
        image = Image.open(BRAND / (name + '.png')).convert('RGBA')
        image.thumbnail((box[2] - box[0], box[3] - box[1]), RESAMPLE)
        board.alpha_composite(image, (box[0], box[1]))
    board.save(BRAND / 'binder-review.png')
    wrapper('binder-review', 'binder-review.png', *board.size)
    print('Generated approved-PNG Android icons, mask previews, lockup, store and press exports.')


if __name__ == '__main__':
    main()
