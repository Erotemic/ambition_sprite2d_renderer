#!/usr/bin/env python3
"""Measure cropped rotations against the previous padded-square painter.

Run each case in a fresh process. Compare the composed frame digests.
These are synthetic part geometries, not a complete character build.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path


def measure(case, legacy, count):
    from PIL import Image, ImageDraw
    from ambition_sprite2d_renderer.authoring import rigdoc
    from ambition_sprite2d_renderer.core.draw import rotate_transparent_sprite

    def padded_square(sprite, pivot, angle, resample):
        w, h = sprite.size
        px, py = pivot
        radius = math.ceil(max(math.hypot(x - px, y - py)
                               for x in (0, w) for y in (0, h))) + 2
        pad = Image.new('RGBA', (2 * radius, 2 * radius))
        pad.alpha_composite(sprite, (radius - round(px), radius - round(py)))
        return rotate_transparent_sprite(pad, -angle, center=(radius, radius),
                                         resample=resample), (radius, radius)

    if legacy:
        rigdoc._rotate_bounded = padded_square
    shape, pivot, at = {
        'centered': ((360, 420), (180, 210), (840, 680)),
        'limb': ((120, 500), (60, 30), (840, 400)),
        'exterior': ((180, 220), (-750, 520), (200, 980)),
    }[case]
    sprite = Image.new('RGBA', shape)
    draw = ImageDraw.Draw(sprite)
    draw.ellipse((0, 0, shape[0]-1, shape[1]-1), fill=(180, 70, 20, 230))
    draw.rectangle((4, 4, shape[0]//2, shape[1]//2), fill=(20, 140, 210, 175))
    digest = hashlib.sha256()
    start = time.perf_counter()
    for index in range(count):
        angle = -32.0 + index * 64.0 / max(1, count-1)
        canvas = Image.new('RGBA', (1680, 1360))
        rigdoc.blit_rotated(canvas, sprite, pivot, at, angle)
        digest.update(canvas.tobytes())
    seconds = time.perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({'seconds': seconds, 'peak_rss_bytes': peak if sys.platform == 'darwin' else peak*1024,
                      'output_sha256': digest.hexdigest()}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=16)
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--case', choices=['centered', 'limb', 'exterior'], nargs='+',
                        default=['centered', 'limb', 'exterior'])
    parser.add_argument('--measure', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--legacy', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.count < 1 or args.repeat < 1:
        parser.error('count and repeat must be positive')
    if args.measure:
        measure(args.case[0], args.legacy, args.count)
        return
    here = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONPATH=str(here))
    for case in args.case:
        digests = set()
        for legacy in (True, False):
            cmd = [sys.executable, __file__, '--measure', '--case', case,
                   '--count', str(args.count)] + (['--legacy'] if legacy else [])
            samples = [json.loads(subprocess.check_output(cmd, env=env, text=True))
                       for _ in range(args.repeat)]
            digests.update(sample['output_sha256'] for sample in samples)
            print(json.dumps({'case': case, 'implementation': 'square' if legacy else 'bounded',
                              'count': args.count,
                              'median_seconds': statistics.median(s['seconds'] for s in samples),
                              'median_peak_rss_bytes': statistics.median(s['peak_rss_bytes'] for s in samples),
                              'samples': samples}), flush=True)
        assert len(digests) == 1, f'{case}: output pixels changed'


if __name__ == '__main__':
    main()
