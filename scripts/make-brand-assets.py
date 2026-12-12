#!/usr/bin/env python3
"""Export Android and PNG assets from Binder's approved traced SVG artwork.

Requires Python 3, PyGObject (librsvg 2) and pycairo. SVG paths remain the source
of truth. Run trace-brand-reference.py only when deliberately retracing the source.
"""
from pathlib import Path
import xml.etree.ElementTree as ET
import cairo
import gi
from vector_paths import compact_path, path_groups, simplify_path

gi.require_version('Rsvg', '2.0')
from gi.repository import Rsvg

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / 'docs/branding'
DRAWABLE = ROOT / 'app/src/main/res/drawable'
PRESS = ROOT / 'docs/press/assets'
NS = '{http://www.w3.org/2000/svg}'


def render(svg, path, width, height):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    rect = Rsvg.Rectangle()
    rect.x, rect.y, rect.width, rect.height = 0, 0, width, height
    Rsvg.Handle.new_from_data(svg.encode()).render_document(cairo.Context(surface), rect)
    surface.write_to_png(str(path))


def vector(svg, size=108, mono=False, wordmark=False):
    root = ET.fromstring(svg)
    _, _, w, h = map(float, root.attrib['viewBox'].split())
    if wordmark:
        viewport=(w,h); width,height=w/h*18,18; group=''
    else:
        viewport=(108,108); width=height=size
        # Launchers reveal the central 72 of 108 units. Map the original tile there,
        # keeping one scale for the entire drawing and adding transparent canvas padding.
        scale=(108*1.14 if size==24 else 72)/max(w,h)
        group=f'android:scaleX="{scale:.8f}" android:scaleY="{scale:.8f}" android:translateX="{(108-w*scale)/2:.6f}" android:translateY="{(108-h*scale)/2:.6f}"'
    paths=[]
    for p in root.findall(NS+'path'):
        if (mono or wordmark) and p.get('fill')!='#0861BD':continue
        color='#FFFFFF' if wordmark or mono else p.get('fill')
        # Simplify only Android exports; the approved SVG source stays unchanged.
        # Use a subpixel source-space tolerance, retaining all components and holes.
        # Each disconnected filled element is exported separately for efficient parsing.
        data = simplify_path(p.attrib['d'], error=.6)
        for component in path_groups(data):
            component = compact_path(component)
            if len(component) > 3000:
                raise ValueError("Android vector component exceeds the path complexity limit")
            paths.append(f'        <path android:fillColor="{color}" android:fillType="evenOdd" android:pathData="{component}" />')
    body='\n'.join(paths)
    if group:body=f'    <group {group}>\n{body}\n    </group>'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Generated from approved Binder SVG artwork by scripts/make-brand-assets.py. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="{width:.3f}dp" android:height="{height:.3f}dp" android:viewportWidth="{viewport[0]:.3f}" android:viewportHeight="{viewport[1]:.3f}">
{body}
</vector>
'''


def main():
    icons={name:(BRAND/f'{name}.svg').read_text() for name in ('binder-icon','binder-launcher','binder-themed','binder-lockup','binder-wordmark')}
    for name,svg in icons.items():
        root=ET.fromstring(svg); w,h=map(float,(root.get('width'),root.get('height')))
        width=768 if name=='binder-lockup' else 512
        render(svg,BRAND/f'{name}.png',width,round(width*h/w))
    (DRAWABLE/'ic_launcher_foreground.xml').write_text(vector(icons['binder-icon']))
    (DRAWABLE/'ic_launcher_monochrome.xml').write_text(vector(icons['binder-themed'],mono=True))
    (DRAWABLE/'ic_notification.xml').write_text(vector(icons['binder-themed'],size=24,mono=True))
    (DRAWABLE/'ic_wordmark.xml').write_text(vector(icons['binder-wordmark'],wordmark=True))
    render(icons['binder-icon'],ROOT/'fastlane/metadata/android/en-US/images/icon.png',512,512)
    render(icons['binder-icon'],PRESS/'binder-icon-512.png',512,512)
    for inverse in (False,True):
        name='binder-wordmark-inverse' if inverse else 'binder-wordmark'
        svg=icons['binder-wordmark']
        if inverse:svg=svg.replace('#0861BD','#FFFFFF')
        (PRESS/f'{name}.svg').write_text(svg)
        render(svg,PRESS/f'{name}-1200.png',1200,327)
    # Reassemble the variants at the reference board's original sizes and positions.
    board=ET.Element(NS+'svg', {'width':'1536','height':'1024','viewBox':'0 0 1536 1024'})
    ET.SubElement(board, NS+'rect', {'width':'1536','height':'1024','fill':'#FFFFFF'})
    for name,x,y,w,h in [('binder-icon',63,146,742,751),('binder-launcher',842,180,302,306),('binder-themed',1173,184,294,296),('binder-lockup',858,608,617,209)]:
        part=ET.fromstring(icons[name])
        part.attrib.update(x=str(x),y=str(y),width=str(w),height=str(h))
        board.append(part)
    board_svg=ET.tostring(board,encoding='unicode')
    (BRAND/'binder-review.svg').write_text(board_svg)
    render(board_svg,BRAND/'binder-review.png',1536,1024)
    # Mask previews use the same central-72 transform as the Android foreground.
    source=ET.fromstring(icons['binder-icon'])
    _,_,w,h=map(float,source.attrib['viewBox'].split())
    scale=72/max(w,h)
    art=''.join(ET.tostring(path,encoding='unicode') for path in source.findall(NS+'path'))
    for name,mask in [('circle','<circle cx="54" cy="54" r="36"/>'),('squircle','<rect x="18" y="18" width="72" height="72" rx="17"/>')]:
        preview=f'<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="18 18 72 72"><defs><clipPath id="mask">{mask}</clipPath></defs><g clip-path="url(#mask)"><rect x="18" y="18" width="72" height="72" fill="#0861BD"/><g transform="translate({(108-w*scale)/2},{(108-h*scale)/2}) scale({scale})">{art}</g></g></svg>'
        (BRAND/f'binder-android-{name}.svg').write_text(preview)
        render(preview,BRAND/f'binder-android-{name}.png',512,512)
    print('Exported approved Binder SVGs to Android, store, press and preview assets.')


if __name__=='__main__':main()
