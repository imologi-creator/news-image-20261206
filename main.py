#!/usr/bin/env python3
"""news-image-20261206 entry: copy the front-page image to /output/entry.png.

The image (entry.png, 1024x1024) is the entry: a newspaper front page
summing up Sunday 6 December 2026 world news in one picture — 29 dated
stories, 7 regions, 12 fields, a UTC timeline, a Day in Numbers strip, a
world map with numbered pins, and a DATE CHECK naming the big stories left
out because they broke before Sunday. This program only copies that image
to the grader's output directory, using the standard library only, so both
runs write the same bytes.
"""
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    src = os.path.join(HERE, "entry.png")
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    with open(dst, "rb") as fh:
        data = fh.read()
    if (not data.startswith(b"\x89PNG\r\n\x1a\n")
            or data[-8:-4] != b"IEND" or data[-12:-8] != b"\x00\x00\x00\x00"):
        print("entry.png is not a whole PNG", file=sys.stderr)
        return 1
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        print("entry.png is %dx%d, expected 1024x1024" % (width, height),
              file=sys.stderr)
        return 1
    print("wrote %s (%d bytes)" % (dst, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
