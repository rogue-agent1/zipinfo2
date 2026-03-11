#!/usr/bin/env python3
"""zipinfo2 - ZIP archive inspector and extractor.

Single-file, zero-dependency CLI.
"""

import sys
import argparse
import zipfile
import os
from datetime import datetime


def human_size(b):
    for u in ["B", "KB", "MB", "GB"]:
        if b < 1024: return f"{b:.1f}{u}"
        b /= 1024
    return f"{b:.1f}TB"


def cmd_list(args):
    with zipfile.ZipFile(args.file) as zf:
        infos = zf.infolist()
        total_compressed = 0
        total_uncompressed = 0
        for info in sorted(infos, key=lambda i: i.filename):
            if info.is_dir(): continue
            ratio = (1 - info.compress_size / info.file_size) * 100 if info.file_size else 0
            date = datetime(*info.date_time).strftime("%Y-%m-%d %H:%M")
            total_compressed += info.compress_size
            total_uncompressed += info.file_size
            if args.verbose:
                print(f"  {human_size(info.file_size):>9s} → {human_size(info.compress_size):>9s} ({ratio:4.1f}%)  {date}  {info.filename}")
            else:
                print(f"  {human_size(info.file_size):>9s}  {info.filename}")
        overall = (1 - total_compressed / total_uncompressed) * 100 if total_uncompressed else 0
        files = sum(1 for i in infos if not i.is_dir())
        dirs = sum(1 for i in infos if i.is_dir())
        print(f"\n  {files} files, {dirs} dirs")
        print(f"  {human_size(total_uncompressed)} → {human_size(total_compressed)} ({overall:.1f}% compression)")


def cmd_search(args):
    with zipfile.ZipFile(args.file) as zf:
        query = args.query.lower()
        found = [i for i in zf.infolist() if query in i.filename.lower()]
        for info in found:
            print(f"  {human_size(info.file_size):>9s}  {info.filename}")
        print(f"\n  {len(found)} matches")


def cmd_verify(args):
    try:
        with zipfile.ZipFile(args.file) as zf:
            bad = zf.testzip()
            if bad:
                print(f"  ❌ Corrupt file: {bad}")
                return 1
            print(f"  ✅ {args.file} — OK ({len(zf.infolist())} entries)")
    except zipfile.BadZipFile as e:
        print(f"  ❌ Bad ZIP: {e}")
        return 1


def cmd_create(args):
    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in args.files:
            if os.path.isdir(path):
                for root, dirs, files in os.walk(path):
                    for f in files:
                        fp = os.path.join(root, f)
                        zf.write(fp)
            else:
                zf.write(path)
    size = os.path.getsize(args.output)
    print(f"  Created {args.output} ({human_size(size)})")


def main():
    p = argparse.ArgumentParser(prog="zipinfo2", description="ZIP archive inspector")
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("list", aliases=["ls"], help="List contents"); s.add_argument("file"); s.add_argument("-v", "--verbose", action="store_true")
    s = sub.add_parser("search", aliases=["s"], help="Search files"); s.add_argument("file"); s.add_argument("query")
    s = sub.add_parser("verify", help="Verify archive"); s.add_argument("file")
    s = sub.add_parser("create", aliases=["c"], help="Create ZIP"); s.add_argument("output"); s.add_argument("files", nargs="+")
    args = p.parse_args()
    if not args.cmd: p.print_help(); return 1
    cmds = {"list": cmd_list, "ls": cmd_list, "search": cmd_search, "s": cmd_search,
            "verify": cmd_verify, "create": cmd_create, "c": cmd_create}
    return cmds[args.cmd](args) or 0


if __name__ == "__main__":
    sys.exit(main())
