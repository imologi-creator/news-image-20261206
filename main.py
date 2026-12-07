#!/usr/bin/env python3
"""Deliver the rendered front page to the grader.

The artwork lives in entry.png beside this file. This program checks that
the file is a genuine PNG of exactly 1024 by 1024 pixels and then drops a
byte-for-byte copy into the output directory. If anything looks wrong it
refuses to run and says why, so a broken image never gets submitted by
accident.
"""

import os
import struct
import sys
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IMAGE_NAME = "entry.png"
EXPECTED_SIDE = 1024
OUTPUT_DIRECTORY_ENV = "MAKEFUN_OUTPUT_DIR"
FALLBACK_OUTPUT_DIRECTORY = "/output"
FILE_MODE = 0o644


def complain(message):
    """Print a failure to stderr and stop with a non-zero status."""
    print(f"entry: {message}", file=sys.stderr)
    sys.exit(1)


def source_path():
    """entry.png sits in the same folder as this script."""
    return Path(__file__).resolve().parent / IMAGE_NAME


def read_image(path):
    """Read the source bytes, complaining if the file is absent."""
    if not path.is_file():
        complain(f"no source image found at {path}")
    try:
        return path.read_bytes()
    except OSError as exc:
        complain(f"could not read {path}: {exc}")


def check_signature(data):
    """The first eight bytes must be the PNG magic number."""
    if len(data) < len(PNG_SIGNATURE) or data[:8] != PNG_SIGNATURE:
        complain("source is not a PNG file (bad signature)")


def read_dimensions(data):
    """Pull width and height out of the IHDR chunk."""
    # Layout: 8-byte signature, then a 4-byte length, a 4-byte chunk type,
    # then the IHDR payload whose first eight bytes are width and height.
    if len(data) < 24:
        complain("source is too short to hold a PNG header")
    if struct.unpack(">I", data[8:12])[0] != 13:
        complain("IHDR chunk has the wrong length")
    if data[12:16] != b"IHDR":
        complain("first chunk is not IHDR, not a normal PNG")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def check_dimensions(data):
    """The page must be exactly 1024 by 1024 pixels."""
    width, height = read_dimensions(data)
    if width != EXPECTED_SIDE or height != EXPECTED_SIDE:
        complain(f"expected {EXPECTED_SIDE}x{EXPECTED_SIDE}, got {width}x{height}")


def check_chunks(data):
    """Walk every chunk, verify its CRC, and demand a clean IEND ending."""
    offset = 8
    saw_image_data = False
    while True:
        if offset + 8 > len(data):
            complain("PNG ends in the middle of a chunk header")
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        chunk_type = data[offset + 4:offset + 8]
        end = offset + 8 + length + 4
        if end > len(data):
            complain(f"chunk {chunk_type.decode('ascii', 'replace')} is cut short")
        payload = data[offset + 8:offset + 8 + length]
        stored_crc = struct.unpack(">I", data[offset + 8 + length:end])[0]
        if zlib.crc32(chunk_type + payload) & 0xFFFFFFFF != stored_crc:
            complain(f"chunk {chunk_type.decode('ascii', 'replace')} fails its CRC check")
        if chunk_type == b"IDAT":
            saw_image_data = True
        if chunk_type == b"IEND":
            if end != len(data):
                complain("trailing bytes after the IEND chunk")
            break
        offset = end
    if not saw_image_data:
        complain("PNG holds no image data (no IDAT chunk)")


def destination_folder():
    """Output folder from the environment, or /output when unset."""
    chosen = os.environ.get(OUTPUT_DIRECTORY_ENV) or FALLBACK_OUTPUT_DIRECTORY
    return Path(chosen)


def deliver(data, folder):
    """Write the copy, make the folder if needed, set file mode 0644."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        complain(f"could not create output folder {folder}: {exc}")
    target = folder / IMAGE_NAME
    try:
        target.write_bytes(data)
    except OSError as exc:
        complain(f"could not write {target}: {exc}")
    try:
        os.chmod(target, FILE_MODE)
    except OSError as exc:
        complain(f"could not set permissions on {target}: {exc}")
    written = target.stat().st_size
    if written != len(data):
        complain(f"copy is incomplete: wrote {written} of {len(data)} bytes")
    return target


def main():
    data = read_image(source_path())
    check_signature(data)
    check_dimensions(data)
    check_chunks(data)
    target = deliver(data, destination_folder())
    print(f"delivered {target} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
