#!/usr/bin/env python3
"""Fintech Doctor: pick up a company's brand so its dashboard looks like theirs.

Reads (never writes) a few well-known files in the project: web manifests,
theme-color meta tags, Tailwind config, CSS custom properties, and a logo file.
Returns an accent color that is safe to read on the dashboard background and,
if one exists, the logo as a data URI. Overrides live outside the project in
~/.fintech-doctor/<project>.theme.json (set with `progress.py theme`).

    theme.py <repo>            print what was detected
"""
from __future__ import annotations

import base64
import colorsys
import fnmatch
import json
import os
import re
import stat
import sys
from pathlib import Path

BG = (0xF7, 0xF4, 0xEC)
DEFAULT_ACCENT = "#1F3328"
MAX_LOGO = 150_000
SKIP = {"node_modules", ".git", ".next", "dist", "build", "out", "coverage", ".venv", "vendor"}

COLOR_FILES = [
    # (glob, regex, label). First match wins, in this order.
    ("**/manifest.json", r'"theme_color"\s*:\s*"([^"]+)"', "web manifest theme_color"),
    ("**/site.webmanifest", r'"theme_color"\s*:\s*"([^"]+)"', "web manifest theme_color"),
    ("**/manifest.webmanifest", r'"theme_color"\s*:\s*"([^"]+)"', "web manifest theme_color"),
    ("**/app/manifest.ts", r"theme_color\s*:\s*['\"]([^'\"]+)['\"]", "app manifest theme_color"),
    ("**/tailwind.config.*", r"\b(?:brand|primary|accent)\b['\"]?\s*:\s*(?:\{[^}]*?(?:DEFAULT|500|600)['\"]?\s*:\s*)?['\"]([^'\"]+)['\"]", "Tailwind brand/primary color"),
    ("**/*.css", r"--(?:color-)?(?:brand|primary|accent)\s*:\s*([^;]+);", "CSS --brand/--primary"),
    ("**/layout.tsx", r"themeColor\s*:\s*['\"]([^'\"]+)['\"]", "Next.js themeColor"),
    ("**/*.html", r'<meta[^>]+name=["\']theme-color["\'][^>]+content=["\']([^"\']+)', "theme-color meta tag"),
]
LOGO_NAMES = ["logo.svg", "logo.png", "logo-mark.svg", "logomark.svg", "icon.svg", "favicon.svg", "icon.png",
              "apple-touch-icon.png", "logo.webp"]
LOGO_DIRS = ["public", "static", "assets", "src/assets", "app", "src/app", "public/images", "images"]


MAX_WALK = 6000      # files looked at, at most
MAX_DEPTH = 8


def _read(p: Path, limit: int) -> bytes | None:
    """Read a regular file inside the project without following symlinks."""
    try:
        if not hasattr(os, "O_NOFOLLOW") and os.path.islink(p):
            return None
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
        with os.fdopen(fd, "rb") as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                return None
            data = fh.read(limit + 1)
        return None if len(data) > limit else data
    except OSError:
        return None


def _walk(root: Path) -> list[Path]:
    out, seen = [], 0
    for dirpath, dirnames, filenames in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP and not d.startswith(".")
                             and not (Path(dirpath) / d).is_symlink() and depth < MAX_DEPTH)
        for name in sorted(filenames):
            seen += 1
            if seen > MAX_WALK:
                return out
            out.append(Path(dirpath) / name)
    return out


def _files(root: Path, pattern: str, listing: list[Path]):
    name_pat = pattern.split("/")[-1]
    need_dir = pattern.split("/")[-2] if pattern.count("/") >= 2 else None
    for p in listing:
        if fnmatch.fnmatch(p.name, name_pat) and (need_dir is None or p.parent.name == need_dir):
            data = _read(p, 400_000)
            if data is not None:
                yield p, data.decode("utf-8", "ignore")


def parse_color(raw: str) -> tuple[int, int, int] | None:
    s = raw.strip().strip("'\"").lower()
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", s)
    if m:
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+).*\)", s)
    if m:
        return tuple(min(255, int(x)) for x in m.groups())
    m = re.fullmatch(r"(?:hsla?\()?\s*([\d.]+)(?:deg)?[ ,]+([\d.]+)%[ ,]+([\d.]+)%.*?\)?", s)
    if m:  # shadcn-style "222.2 47.4% 11.2%"
        h, sat, l = float(m.group(1)) / 360, float(m.group(2)) / 100, float(m.group(3)) / 100
        r, g, b = colorsys.hls_to_rgb(h % 1, l, sat)
        return round(r * 255), round(g * 255), round(b * 255)
    m = re.fullmatch(r"oklch\(\s*([\d.]+)%?\s+([\d.]+)\s+([\d.]+).*\)", s)
    if m:  # rough oklch -> hsl approximation, good enough to pick a hue
        l, c, h = float(m.group(1)), float(m.group(2)), float(m.group(3))
        l = l / 100 if l > 1 else l
        r, g, b = colorsys.hls_to_rgb(h / 360, max(0.0, min(1.0, l * 0.85)), min(1.0, c * 3))
        return round(r * 255), round(g * 255), round(b * 255)
    return None


def _lum(rgb) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def usable(rgb) -> tuple[int, int, int] | None:
    """Keep the hue, make it readable on the cream background (WCAG 4.5:1 so it works for text too)."""
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
    if s < 0.18:            # greys, blacks and whites carry no brand
        return None
    s = min(s, 0.85)
    for _ in range(40):
        cand = tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, s))
        if contrast(cand, BG) >= 4.5:
            return cand
        l -= 0.025
    return None


def hexify(rgb) -> str:
    return "#" + "".join(f"{v:02X}" for v in rgb)


def tint(rgb, amount=0.88) -> str:
    return hexify(tuple(round(v + (b - v) * amount) for v, b in zip(rgb, BG)))


def _safe_svg(data: bytes) -> bool:
    low = data.lower().lstrip()
    if not (low.startswith(b"<svg") or low.startswith(b"<?xml")) or b"<svg" not in low[:2000]:
        return False  # not an SVG: refuse, so a renamed secret can't ride along
    return not re.search(rb"<script|\son\w+\s*=|javascript:|<foreignobject|<!entity|<!doctype|href\s*=\s*['\"](?!#)", low)


def _image(data: bytes, suffix: str) -> str | None:
    """Return a data URI only for real SVG/PNG/WebP content."""
    if suffix == ".svg" and _safe_svg(data):
        mime = "image/svg+xml"
    elif suffix == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif suffix == ".webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        return None
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def find_logo(root: Path) -> tuple[str, str] | None:
    for d in LOGO_DIRS:
        base = root / d
        if not base.is_dir() or any((root / Path(*Path(d).parts[:i + 1])).is_symlink() for i in range(len(Path(d).parts))):
            continue
        for name in LOGO_NAMES:
            data = _read(base / name, MAX_LOGO)
            uri = _image(data, Path(name).suffix) if data else None
            if uri:
                return uri, str(Path(d) / name)
    return None


def detect(root: Path, override: dict | None = None) -> dict:
    override = override or {}
    out = {"accent": DEFAULT_ACCENT, "accent_soft": tint(parse_color(DEFAULT_ACCENT)), "logo": None,
           "source": "default", "logo_source": None, "adjusted": False}
    if override.get("off"):
        return out
    raw, source = None, None
    if override.get("accent"):
        raw, source = override["accent"], "your override"
    else:
        listing = _walk(root)
        for pattern, rx, label in COLOR_FILES:
            for f, text in _files(root, pattern, listing):
                m = re.search(rx, text, re.I | re.S)
                if m and parse_color(m.group(1)) and usable(parse_color(m.group(1))):
                    raw, source = m.group(1), f"{label} ({f.relative_to(root)})"
                    break
            if raw:
                break
    rgb = parse_color(raw) if raw else None
    good = usable(rgb) if rgb else None
    if good:
        out.update(accent=hexify(good), accent_soft=tint(good), source=source, adjusted=good != rgb)
    if override.get("logo"):
        p = Path(override["logo"]).expanduser()
        data = _read(p, MAX_LOGO)
        uri = _image(data, p.suffix.lower()) if data else None
        if uri:
            out.update(logo=uri, logo_source="your override")
    elif not override.get("no_logo"):
        found = find_logo(root)
        if found:
            out.update(logo=found[0], logo_source=found[1])
    return out


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    t = detect(Path(sys.argv[1]).resolve())
    print(json.dumps({k: (v[:40] + "…" if k == "logo" and v else v) for k, v in t.items()}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
