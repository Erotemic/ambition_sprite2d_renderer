"""Render Mallory's experimental mesh art, without publishing game assets."""
import argparse
from pathlib import Path
from .mallory import head_scene, coat_scene, uniform_full, render, ARM_POSES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("head", "bust", "full", "bare"), default="full")
    parser.add_argument("--angles", nargs="+", type=int, default=[0,45,90,135,180,-45])
    parser.add_argument("--size", type=int, default=800)
    parser.add_argument("--supersample", type=int, default=2)
    parser.add_argument("--mood", choices=("sly","surprise","delight"), default="sly")
    parser.add_argument("--pose", choices=ARM_POSES, default="dossier")
    args = parser.parse_args()
    if args.size < 32 or args.supersample < 1:
        parser.error("size must be at least 32 and supersample at least 1")
    meshes = head_scene(glasses=args.mode != "bare")
    if args.mode == "full":
        meshes += uniform_full(pose=args.pose)
    elif args.mode == "bust":
        meshes += coat_scene()
    args.output.mkdir(parents=True, exist_ok=True)
    for angle in args.angles:
        image = render(meshes, angle, size=args.size, ss=args.supersample,
                       full=args.mode == "full", bust=args.mode == "bust", mood=args.mood)
        image.save(args.output / f"{angle:03d}.png")
        print(f"rendered {args.mode} {angle}", flush=True)


if __name__ == "__main__":
    main()
