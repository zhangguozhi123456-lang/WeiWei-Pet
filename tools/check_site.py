"""Offline structural checks for the static GitHub Pages directory."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
site = ROOT / "site"
html = (site / "index.html").read_text("utf8")
media = site / "media"
clips = json.loads((media / "clips.js").read_text("utf8").split("=", 1)[1].strip().rstrip(";"))
assert set(clips) == set("idle mouse typing slam pet heart cheek wave sleep".split())


class Check(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in ("href", "src"):
                continue
            url = urlsplit(value)
            if url.scheme:
                assert tag == "a" and url.scheme == "https" and url.hostname == "github.com", value
            elif url.path:
                p = (site / url.path).resolve()
                assert p.is_relative_to(site) and p.is_file(), value
            elif url.fragment:
                assert f'id="{url.fragment}"' in html, value


Check().feed(html)
for tag, clip in clips.items():
    assert 0 < clip["n"] <= clip["total"] <= 192
    for i in range((clip["total"] + 11) // 12):
        assert (media / f"{tag}-{i}.webp").stat().st_size > 100
for name in ("WeiWei-Pet-Windows-Setup.exe", "WeiWei-Pet-Windows-Portable.zip", "SHA256SUMS.txt"):
    assert f"/releases/latest/download/{name}" in html
for p in site.rglob("*"):
    assert not p.is_symlink()
    if p.is_file():
        assert p.suffix in {".html", ".js", ".css", ".webp", ".svg"} and p.stat().st_size < 5_000_000
assert not re.search(r"__[A-Z_]+__", html), "Unresolved account placeholders"
print("Ready. Checked 9 actions, page resources and permanent download targets.")
