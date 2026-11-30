#!/usr/bin/env python3
"""Compare a synthetic page-less build and sparse replay in fresh processes.

Use --legacy-pythonpath for a baseline renderer checkout. No real publication
store is changed. Each case must have the same output digest in both versions.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import tempfile
import time


def measure(case, frames):
    from PIL import Image, ImageDraw
    from ambition_sprite2d_renderer.authoring import rigdoc, sheet_build, part_flipbook
    started = time.monotonic()
    result = hashlib.sha256()
    if case == 'replay':
        image = Image.new('RGBA', (840, 680))
        ImageDraw.Draw(image).rectangle((40, 50, 790, 620), fill=(15, 230, 70, 255))
        candidate = image.copy()
        ImageDraw.Draw(candidate).rectangle((100, 100, 114, 114), fill=(255, 20, 50, 255))
        for _ in range(frames):
            wrong, drawn = part_flipbook.wrong_pixels(image, candidate, threshold=64, radius=1)
            result.update(wrong.tobytes())
            result.update(drawn.tobytes())
    else:
        size = (640, 480)
        piece = Image.new('RGBA', (120, 220), (80, 130, 230, 255))
        ImageDraw.Draw(piece).ellipse((12, 40, 85, 155), fill=(210, 90, 60, 255))
        rows = [(f'pose{i}', 10, 100) for i in range(frames // 10)]
        def render(row, index, count):
            canvas = Image.new('RGBA', (size[0] * 2, size[1] * 2))
            rigdoc.blit_rotated(canvas, piece, (60, 110), (500 + index * 12, 600 + int(row[4:]) * 4),
                                index * 3, part_name='body')
            return rigdoc.downsampled_canvas(canvas, size)
        with tempfile.TemporaryDirectory(prefix='ambition-part-bench-') as work:
            outputs = sheet_build.build_sheet('bench_parts', rows, render, Path(work), frame_size=size,
                parts=True, auto_crop=False, animation_key_map={name:name for name, _, _ in rows})
            assert outputs['spritesheet'] is None
            for key in ('yaml', 'ron', 'canonical', 'canonical_transparent'):
                result.update(outputs[key].read_bytes())
            book = outputs['flipbook']
            result.update(book.to_ron().encode())
            for page in book.pages:
                result.update(page.tobytes())
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({'seconds':time.monotonic()-started, 'peak_rss_bytes':peak if sys.platform=='darwin' else peak*1024,
                      'output_sha256':result.hexdigest()}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--legacy-pythonpath', type=Path)
    p.add_argument('--repeat', type=int, default=3)
    p.add_argument('--frames', type=int, default=80)
    p.add_argument('--case', choices=['sheet', 'replay'], nargs='+', default=['sheet','replay'])
    p.add_argument('--measure', action='store_true', help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.measure:
        measure(args.case[0], args.frames)
        return
    if args.frames < 10 or args.frames % 10:
        p.error('--frames must be a positive multiple of ten')
    if args.repeat < 1:
        p.error('--repeat must be positive')
    here = Path(__file__).resolve().parents[1]
    for case in args.case:
        digests = set()
        for path, label in ([(args.legacy_pythonpath,'legacy')] if args.legacy_pythonpath else []) + [(here,'updated')]:
            samples=[]
            for _ in range(args.repeat):
                env = dict(os.environ, PYTHONPATH=str(path), AMBITION_ART_REFERENCE_SPILL='0')
                output = subprocess.check_output([sys.executable,__file__,'--measure','--case',case,'--frames',str(args.frames)],env=env,text=True)
                samples.append(json.loads(output.splitlines()[-1]))
            digests.update(s['output_sha256'] for s in samples)
            print(json.dumps({'case':case,'implementation':label,'frames':args.frames,'median_seconds':statistics.median(s['seconds'] for s in samples),
                  'median_peak_rss_bytes':statistics.median(s['peak_rss_bytes'] for s in samples), 'samples':samples}),flush=True)
        assert len(digests)==1, f'{case}: outputs changed'


if __name__ == '__main__':
    main()
