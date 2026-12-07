"""Static PNG images of the results page's charts for the README (GitHub does not run the page's scripts).
Each image is one card of results/<release>/RESULTS.html, rendered in the light theme by headless Chrome, then trimmed.

  python3 tools/readme_charts.py results/0.4.4/RESULTS.html docs/assets/0.4.4
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SHOTS = {   # image name -> CSS selector of the page parts to keep
    "headline": "section.verdict, section.kpis",
    "accuracy_overall": "section[aria-labelledby=c1t]",
    "accuracy_by_type": "section[aria-labelledby=c2t]",
    "difference_vs_mem0": "section[aria-labelledby=c3t]",
    "difference_vs_0.4.2": "section[aria-labelledby=c3bt]",
    "why_it_gained": "div.two:has(section[aria-labelledby=c4t])",
    "not_found_floor": "section[aria-labelledby=c5bt]",
    "accuracy_by_history": "section[aria-labelledby=c6t]",
}
KEEP_JS = """<style>.theme-btn{display:none}details.tbl{display:none}</style><script>
window.addEventListener('load',()=>{const w=document.querySelector('.wrap');const k=[...document.querySelectorAll(%r)];w.replaceChildren(...k);});
</script></body>"""


def trim(path: Path) -> None:
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((2, 2)))
    box = ImageChops.difference(im, bg).getbbox()
    if box:
        l, t, r, b = box
        im.crop((max(0, l - 16), max(0, t - 16), min(im.width, r + 16), min(im.height, b + 16))).save(path, optimize=True)


def main(page: str, outdir: str) -> None:
    html = Path(page).read_text()
    html = html.replace('<html lang="en">', '<html lang="en" data-theme="light">', 1)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, sel in SHOTS.items():
            f = Path(tmp) / f"{name}.html"
            f.write_text(html.replace("</body>", KEEP_JS % sel, 1))
            png = out / f"{name}.png"
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                            "--window-size=1000,1400", f"--screenshot={png}", f.as_uri()], check=True, capture_output=True)
            trim(png)
            print(name, Image.open(png).size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
