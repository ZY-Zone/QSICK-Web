#!/usr/bin/env python3
"""把公开文件复制到 .dist/，供部署上传使用（不进入版本库）。

复制完成后给资源引用加内容哈希（assets/…?v=<sha256 前 10 位>），HTML 里的
href/src 与 CSS 里的 url() 一并处理。serve.py 对带 ?v= 的请求返回
一年期 immutable 缓存：回访用户不再需要为 CSS/JS/字体逐个发 304 重新验证，
而内容一变哈希就变，不会命中旧缓存。
"""

from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / ".dist"

PUBLIC_FILES = [
    "index.html",
    "about.html",
    "easy.html",
    "404.html",
    "favicon.ico",
    "site.webmanifest",
    "robots.txt",
    "sitemap.xml",
]

VERSIONED_EXT = {".css", ".js", ".mjs", ".woff2", ".woff", ".webp", ".png", "jpg", ".jpeg", ".svg", ".ico"}
HTML_REF = re.compile(r'(\b(?:href|src)=")((?:/QSICK/|\.\./)?assets/[^"?#]+)(")')
CSS_URL = re.compile(r"""url\(\s*(["']?)([^)"']+?)\1\s*\)""")


def version_assets(dist: Path) -> int:
    """给 .dist 里的资源引用加 ?v=哈希，返回改写的引用数量。"""
    hashes = {
        p.relative_to(dist).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()[:10]
        for p in dist.rglob("*")
        if p.is_file() and p.suffix.lower() in VERSIONED_EXT
    }
    if not hashes:
        return 0
    count = 0

    def html_repl(m):
        nonlocal count
        ref = m.group(2)
        key = ref[len("/QSICK/"):] if ref.startswith("/QSICK/") else (ref[3:] if ref.startswith("../") else ref)
        h = hashes.get(key)
        if not h:
            return m.group(0)
        count += 1
        return f"{m.group(1)}{ref}?v={h}{m.group(3)}"

    for html in dist.rglob("*.html"):
        raw = html.read_bytes()
        new = HTML_REF.sub(html_repl, raw.decode("utf-8")).encode("utf-8")
        if new != raw:
            html.write_bytes(new)

    for css in dist.rglob("*.css"):
        raw = css.read_bytes()

        def css_repl(m, _css=css):
            nonlocal count
            quote, ref = m.group(1), m.group(2)
            if re.match(r"^(data:|https?:|#|/)", ref):
                return m.group(0)
            target = (_css.parent / ref.split("?")[0]).resolve()
            try:
                key = target.relative_to(dist.resolve()).as_posix()
            except ValueError:
                return m.group(0)
            h = hashes.get(key)
            if not h:
                return m.group(0)
            count += 1
            # 必须与 <link rel="preload"> 的 URL 完全一致，预加载才能被复用
            return f"url({quote}{ref.split('?')[0]}?v={h}{quote})"

        new = CSS_URL.sub(css_repl, raw.decode("utf-8")).encode("utf-8")
        if new != raw:
            css.write_bytes(new)

    return count


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    for name in PUBLIC_FILES:
        src = ROOT / name
        if src.is_file():
            shutil.copy2(src, DIST / name)
        else:
            print(f"missing: {name}")
    assets = ROOT / "assets"
    if assets.is_dir():
        shutil.copytree(assets, DIST / "assets")
    docs = ROOT / "docs"
    if docs.is_dir():
        shutil.copytree(docs, DIST / "docs")
    refs = version_assets(DIST)
    total = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    print(f"staged {DIST} ({total / 1024:.1f} KiB, {refs} cache-busted refs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
