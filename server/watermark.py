#!/usr/bin/env python3
"""给 PNG 写入不可见的字节级水印（PNG tEXt 块，不改变像素与显示效果）。

用法：
    python server/watermark.py assets/img/character.png [其它 png ...]

水印值默认是官网地址；用 `strings 文件名 | grep sickcc` 或解析 PNG 块都能看到，
但任何图片查看器都不会把它渲染出来。重复执行是幂等的。
"""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
KEY = b"QSICK-Watermark"
VALUE = b"https://www.sickcc.online/QSICK/"


def _iter_chunks(data: bytes):
    """产出 (offset, length, type)，offset 指向长度字段。"""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG file")
    pos = len(PNG_SIGNATURE)
    while pos + 12 <= len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        ctype = data[pos + 4 : pos + 8]
        yield pos, length, ctype
        pos += 12 + length
        if ctype == b"IEND":
            return


def has_watermark(data: bytes) -> bool:
    return KEY in data and VALUE in data


def watermark_png(path: Path) -> str:
    """写入 tEXt 水印；返回 'added' / 'present'。"""
    data = path.read_bytes()
    if has_watermark(data):
        return "present"

    payload = KEY + b"\x00" + VALUE
    chunk = (
        struct.pack(">I", len(payload))
        + b"tEXt"
        + payload
        + struct.pack(">I", zlib.crc32(b"tEXt" + payload) & 0xFFFFFFFF)
    )
    iend_offset = None
    for offset, _length, ctype in _iter_chunks(data):
        if ctype == b"IEND":
            iend_offset = offset
            break
    if iend_offset is None:
        raise ValueError(f"{path}: missing IEND chunk")
    path.write_bytes(data[:iend_offset] + chunk + data[iend_offset:])
    return "added"


def main(argv: list[str]) -> int:
    files = [Path(arg) for arg in argv[1:]]
    if not files:
        print(__doc__)
        return 2
    for path in files:
        if not path.is_file():
            print(f"skip missing: {path}")
            continue
        try:
            status = watermark_png(path)
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {path}: {exc}")
            return 1
        print(f"{status:7} {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
