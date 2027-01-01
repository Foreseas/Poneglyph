#!/usr/bin/env python3
"""compare_renders - two renders made with the same camera (bl_render.py or preview_glb.py), laid over each other and measured.

python -B compare_renders.py own.png ref.png sheet.png
    sheet: own | reference / both blended half and half | outlines (reference red, own blue; where they agree only red shows)
    table: the picture is cut into a grid; for every cell covered by both models it prints the mean colour of both, the ratio
    own / reference of the brightness, and the grain (fine contrast in percent of the brightness).
python -B compare_renders.py own.png ref.png sheet.png --at chin=0,0.07 cheek=0.16,0.33 --window=-0.24:0.24,-0.04:0.44
    the same numbers at named places; x, y in the units of the window that both renders were made with (both sides of x are read)

Read the table like this: brightness ratio 0.95 to 1.05 = the same tone. Grain tells apart "darker" from "dotted": stubble, pores
and weave have grain, a painted shadow has none. Match tone AND grain, on renders made with --albedo, before judging lit pictures.
"""

import argparse

import numpy as np
from PIL import Image, ImageFilter

BG = (226, 229, 237)


def load(path, size=None):
    a = Image.open(path).convert('RGBA')
    if size and a.size != size:
        a = a.resize(size)
    b = Image.new('RGB', a.size, BG)
    b.paste(a, (0, 0), a)
    return b, np.asarray(a)[..., 3] > 128


def edges(im):
    g = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1.4))).astype(float)
    gx = np.abs(np.diff(g, axis=1, prepend=g[:, :1]))
    gy = np.abs(np.diff(g, axis=0, prepend=g[:1]))
    return np.clip((gx + gy - 4) / 12, 0, 1)


def cell(im, i0, i1, j0, j1):
    """mean colour, brightness and grain of a rectangle of a picture"""
    rgb = np.asarray(im).astype(float)[i0:i1, j0:j1].reshape(-1, 3).mean(0)
    g = np.asarray(im.convert('L'), float)
    m = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(6)), float)
    mm = m[i0:i1, j0:j1].mean()
    return rgb, mm, 100 * (g - m)[i0:i1, j0:j1].std() / max(mm, 1)


def main():
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    A.add_argument('own'), A.add_argument('ref'), A.add_argument('out')
    A.add_argument('--at', nargs='*', default=[], help='name=x,y places to read')
    A.add_argument('--window', default='-0.6:0.6,-0.05:1.25', help='window of the renders, needed for --at')
    A.add_argument('--grid', type=int, default=12, help='cells across the picture')
    A.add_argument(
        '--box', type=float, default=0.045, help='size of the box around a place, share of the picture width'
    )
    a = A.parse_args()
    o, mo = load(a.own)
    r, mr = load(a.ref, o.size)
    w, h = o.size
    eo, er = edges(o), edges(r)
    ln = np.full((h, w, 3), 245.0)
    ln[..., 1] -= 235 * er
    ln[..., 2] -= 235 * er
    ln[..., 0] -= 235 * eo * (1 - er)
    ln[..., 1] -= 110 * eo * (1 - er)
    sheet = Image.new('RGB', (2 * w, 2 * h), BG)
    sheet.paste(o, (0, 0)), sheet.paste(r, (w, 0)), sheet.paste(Image.blend(o, r, 0.5), (0, h))
    sheet.paste(Image.fromarray(np.clip(ln, 0, 255).astype('uint8')), (w, h))
    sheet.save(a.out)
    both = mo & mr
    print(
        f'saved {a.out}; outline covered by only one of the two: {100 * (mo ^ mr).sum() / max(both.sum(), 1):.1f} % of the common area'
    )

    def row(name, i0, i1, j0, j1):
        (ca, ba, ga), (cb, bb, gb) = cell(o, i0, i1, j0, j1), cell(r, i0, i1, j0, j1)
        rgb = lambda c: ' '.join(f'{v:3.0f}' for v in c)
        print(f'{name:<14} {rgb(ca)}   {rgb(cb)}   {ba / max(bb, 1):5.2f}   {ga:5.1f} {gb:5.1f}')

    print(f'{"place":<14} {"own r g b":<13} {"ref r g b":<13} {"own/ref":<7} grain % own ref')
    if a.at:
        (x0, x1), (y0, y1) = ([float(v) for v in p.split(':')] for p in a.window.split(','))
        px, k = w / (x1 - x0), max(int(a.box * w / 2), 2)
        for item in a.at:
            name, xy = item.split('=')
            x, y = (float(v) for v in xy.split(','))
            for sx in sorted({x, -x}, reverse=True):
                i, j = int((y1 - y) * px), int((sx - x0) * px)
                if k <= i < h - k and k <= j < w - k:
                    row(name + (' (other side)' if sx != x else ''), i - k, i + k, j - k, j + k)
    else:
        n = a.grid
        step = w // n
        for gi in range(h // step):
            for gj in range(n):
                i0, j0 = gi * step, gj * step
                if both[i0 : i0 + step, j0 : j0 + step].mean() > 0.9:
                    row(f'row {gi} col {gj}', i0, i0 + step, j0, j0 + step)


if __name__ == '__main__':
    main()
