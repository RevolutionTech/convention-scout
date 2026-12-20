#!/usr/bin/env python3
"""Command line for convention-scout. Run: python3 build/scout.py --help"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scout.build_convention import build_convention  # noqa: E402
from scout.config import ConfigError, list_convention_ids, load_convention  # noqa: E402
from scout.hub import build_hub  # noqa: E402
from scout.lists import refresh_lists  # noqa: E402
from scout.http import Fetcher, ReplayMiss  # noqa: E402
from scout.scaffold import new_convention  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def add_location_options(parser):
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data", help="folder that holds conventions/<id>/")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "cache", help="downloaded and rendered files, one folder per convention")
    parser.add_argument("--dist-dir", type=Path, default=ROOT / "dist", help="output folder, one folder per convention plus hub/")


def make_parser():
    parser = argparse.ArgumentParser(prog="scout.py", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="build dist/<id>/ for one convention")
    build.add_argument("convention_id")
    build.add_argument("--http-replay", type=Path, help="read recorded responses from this folder instead of the network")
    add_location_options(build)
    build_all = commands.add_parser("build-all", help="build every convention")
    build_all.add_argument("--http-replay", type=Path)
    add_location_options(build_all)
    new = commands.add_parser("new", help="create an empty convention folder")
    new.add_argument("convention_id")
    add_location_options(new)
    hub = commands.add_parser("hub", help="build dist/hub/ that lists the conventions")
    add_location_options(hub)
    refresh = commands.add_parser("refresh-lists", help="run the commands that save the id lists of a convention")
    refresh.add_argument("convention_id")
    refresh.add_argument("--root", type=Path, default=ROOT, help="folder for the commands to run in; its .env file feeds them")
    add_location_options(refresh)
    return parser


def build_one(args, convention_id):
    convention_dir, config = load_convention(args.data_dir, convention_id)
    print(f"== {convention_id}")
    build_convention(convention_dir, config, args.cache_dir / convention_id, args.dist_dir / convention_id, Fetcher(args.http_replay))


def run(args):
    if args.command == "build":
        build_one(args, args.convention_id)
    elif args.command == "build-all":
        convention_ids = list_convention_ids(args.data_dir)
        if not convention_ids:
            print(f"No conventions in {args.data_dir / 'conventions'}. Create one with: scout.py new <id>")
        for convention_id in convention_ids:
            build_one(args, convention_id)
    elif args.command == "refresh-lists":
        convention_dir, config = load_convention(args.data_dir, args.convention_id)
        print("\n".join(refresh_lists(convention_dir, config, args.root)))
    elif args.command == "new":
        print(f"Created {new_convention(args.data_dir, args.convention_id)}")
    elif args.command == "hub":
        entries = build_hub(args.data_dir, args.dist_dir)
        print(f"Hub lists {len(entries)} convention{'' if len(entries) == 1 else 's'}: {args.dist_dir / 'hub'}")
        if not entries:
            print(f"No conventions in {args.data_dir / 'conventions'}. Create one with: scout.py new <id>")


def main():
    args = make_parser().parse_args()
    try:
        run(args)
    except (ConfigError, ReplayMiss, FileNotFoundError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
