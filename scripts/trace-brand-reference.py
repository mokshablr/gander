#!/usr/bin/env python3
"""Trace the approved Binder reference into editable SVG paths, preserving its artwork.

Requires Pillow. Geometry comes from the supplied reference, not a replacement drawing.
Only tiny isolated antialiasing fragments are discarded. No raster is embedded in the SVGs.
"""
from collections import defaultdict
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / 'docs/branding'
SOURCE = BRAND / 'binder-reference.png'
OUTPUT = BRAND / 'legacy-reference'


def components(mask, width, height, minimum=6, interior=False):
    remaining=set(mask)
    kept=set()
    while remaining:
        seed=remaining.pop()
        group={seed}
        stack=[seed]
        boundary=False
        while stack:
            x,y=stack.pop()
            boundary |= x==0 or y==0 or x==width-1 or y==height-1
            for point in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if point in remaining:
                    remaining.remove(point)
                    group.add(point)
                    stack.append(point)
        if len(group)>=minimum and not (interior and boundary): kept.update(group)
    return kept


def distance(point,a,b):
    x,y=point; ax,ay=a; bx,by=b
    dx,dy=bx-ax,by-ay
    if dx==dy==0:return ((x-ax)**2+(y-ay)**2)**.5
    t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
    return ((x-ax-t*dx)**2+(y-ay-t*dy)**2)**.5


def simplify(points,tolerance=.45):
    if len(points)<3:return points
    distances=[distance(p,points[0],points[-1]) for p in points[1:-1]]
    worst=max(distances,default=0)
    if worst<=tolerance:return [points[0],points[-1]]
    at=distances.index(worst)+1
    return simplify(points[:at+1],tolerance)[:-1]+simplify(points[at:],tolerance)


def trace(mask):
    edges=defaultdict(list)
    for x,y in sorted(mask):
        if (x,y-1) not in mask:edges[(x,y)].append((x+1,y))
        if (x+1,y) not in mask:edges[(x+1,y)].append((x+1,y+1))
        if (x,y+1) not in mask:edges[(x+1,y+1)].append((x,y+1))
        if (x-1,y) not in mask:edges[(x,y+1)].append((x,y))
    paths=[]
    while edges:
        start=next(iter(edges)); current=start; loop=[start]
        while True:
            following=edges[current].pop()
            if not edges[current]:del edges[current]
            loop.append(following);current=following
            if current==start:break
        if len(loop)<5:continue
        # Average the raster staircase over a small neighborhood before fitting curves.
        # This keeps the supplied silhouettes while removing pixel corners from the SVG.
        raw=loop[:-1]
        smooth=[(sum(raw[(i+j)%len(raw)][0] for j in range(-2,3))/5,
                 sum(raw[(i+j)%len(raw)][1] for j in range(-2,3))/5) for i in range(len(raw))]
        smooth.append(smooth[0])
        start=smooth[0]
        far=max(range(len(smooth)-1),key=lambda i:(smooth[i][0]-start[0])**2+(smooth[i][1]-start[1])**2)
        pts=simplify(smooth[:far+1])[:-1]+simplify(smooth[far:])[:-1]
        def number(n):return f'{n:.1f}'.rstrip('0').rstrip('.')
        def pair(p):return number(p[0])+','+number(p[1])
        def tangent(i):
            before,point,after=pts[i-1],pts[i],pts[(i+1)%len(pts)]
            dx,dy=(after[0]-before[0])/6,(after[1]-before[1])/6
            length=(dx*dx+dy*dy)**.5
            limit=.4*min(((point[0]-before[0])**2+(point[1]-before[1])**2)**.5,
                         ((after[0]-point[0])**2+(after[1]-point[1])**2)**.5)
            ratio=min(1,limit/length) if length else 0
            return dx*ratio,dy*ratio
        data='M'+pair(pts[0])
        for i,point in enumerate(pts):
            following=pts[(i+1)%len(pts)]
            tx,ty=tangent(i);ux,uy=tangent((i+1)%len(pts))
            data+='C'+pair((point[0]+tx,point[1]+ty))+' '+pair((following[0]-ux,following[1]-uy))+' '+pair(following)
        paths.append(data+'Z')
    return ' '.join(paths)


def export(name,box,kind):
    im=Image.open(SOURCE).convert('RGB').crop(box)
    width,height=im.size; pixels=im.load()
    masks={key:set() for key in ('white','pale','navy','blue')}
    for y in range(height):
        for x in range(width):
            red,green,blue=pixels[x,y]
            if kind=='primary' and not (125<x<610 and 60<y<690):continue
            if red<70 and green<100 and blue<135:
                masks['navy'].add((x,y))
            elif red>240 and green>240 and blue>240:
                masks['white'].add((x,y))
            elif red>70 and green>140 and blue>195 and red<green-10 and green<blue-10:
                masks['pale'].add((x,y))
            elif red<100 and green<165 and blue>140:
                masks['blue'].add((x,y))
    fills={'white':'#FFFFFF','pale':'#9CC9F8','navy':'#1C2939','blue':'#0861BD'}
    out=[]
    if kind=='primary':
        out.append(f'<defs><linearGradient id="background" x2="1" y2="1"><stop stop-color="#0864C2"/><stop offset="1" stop-color="#075BB7"/></linearGradient></defs><rect width="{width}" height="{height}" rx="160" fill="url(#background)"/>')
    elif kind=='launcher':out.append('<ellipse cx="151" cy="153" rx="145" ry="147" fill="#FFFFFF" stroke="#0861BD" stroke-width="8"/>')
    elif kind=='themed':out.append(f'<rect width="{width}" height="{height}" rx="66" fill="#C8E2FF"/>')
    # Disjoint color regions preserve the source's negative spaces and ring holes.
    for key in ('navy','white','pale','blue'):
        if kind=='launcher' and key=='white':continue
        if kind=='wordmark' and name=='binder-wordmark' and key!='blue':continue
        if key=='pale' and kind=='themed':continue
        if key=='blue' and kind=='primary':continue  # Blue holes reveal the original blue ground.
        mask=components(masks[key],width,height,minimum=16,interior=(key=='white' and kind in ('wordmark','launcher')))
        if key=='white' and kind=='themed':mask=components(mask,width,height,minimum=16,interior=True)
        if key=='pale' and kind in ('launcher','themed'): # Exclude the pale backdrop; keep only inner accents.
            mask={(x,y) for x,y in mask if 70<x<width-30 and 90<y<height-35}
        if kind=='launcher' and key=='blue':
            mask={(x,y) for x,y in mask if ((x-151)/139)**2+((y-153)/141)**2<1}
        data=trace(mask)
        if data:out.append(f'<path fill="{fills[key]}" fill-rule="evenodd" d="{data}"/>')
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><title>Binder {kind}</title>'+''.join(out)+'</svg>\n'
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT/f'{name}.svg').write_text(svg)
    print(f'{name}.svg: {width} × {height}')


def main():
    export('binder-icon',(63,146,805,897),'primary')
    export('binder-launcher',(842,180,1144,486),'launcher')
    export('binder-themed',(1173,184,1467,480),'themed')
    export('binder-lockup',(858,608,1475,817),'wordmark')
    export('binder-wordmark',(1023,664,1471,786),'wordmark')


if __name__=='__main__':main()
