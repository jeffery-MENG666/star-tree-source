"""原片的舞台、视角与动态代码。画面坐标按 1024 × 576 计算。"""

from pathlib import Path
import re
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parent / "assets"
W, H, FPS, FRAMES = 1024, 576, 30, 602
OPENING_FRAMES = 254
RIBBON_START, RIBBON_END = 9.0, 10.5
WRITE_START = RIBBON_END + 0.8


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def geometry(t):
    # These camera marks are read from the rising tip at the source timecode.
    tip = np.interp(
        t,
        [5.35, 5.90, 6.22, 6.74, 7.50, 8.0, 8.55, 9.10, 10.2],
        [125, 113, 100, 87, 72, 74, 91, 92, 92],
    )
    return tip + 15, 550


def screen(im, patch, xy):
    x, y = xy
    box = (x, y, x + patch.width, y + patch.height)
    im.paste(ImageChops.screen(im.crop(box), patch), xy)


def make_night():
    im = Image.new("RGB", (W, H), (5, 4, 8))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(241225)
    for _ in range(340):
        x, y = rng.integers([0, 0], [W, H])
        v = int(rng.integers(12, 55))
        d.point((x, y), fill=(v, int(v * 0.86), int(v * 0.93)))
    return im


NIGHT = make_night()


def mono(size):
    for name in ("consola.ttf", "Menlo.ttc", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


MONO, SMALL, TITLE = mono(12), mono(11), mono(14)


ROWS = [
    (-2, 0, "// Christmas Eve"),
    (-2, 0, "const tree = new Pine();"),
    (-2, 0, ""),
    (0, 0.45, "const light = gift.open();"),
    (0.85, 0.78, "await light.spiral();"),
    (3.04, 0.61, "const dust = light.scatter();"),
    (4.12, 0.68, "await dust.gather();"),
    (5.16, 0, ""),
    (5.24, 0.72, "tree.formFrom(dust);"),
]

CODE = ROWS + [
    (8.78, 0, ""),
    (8.86, 0.50, "await dust.trace(ribbon);"),
    (RIBBON_END, 0.50, "tree.tip = heart(dust);"),
    (WRITE_START, 0.85, 'write("Merry Christmas");'),
]


def code(im, t, rows=CODE):
    d = ImageDraw.Draw(im)
    d.text((25, 40), "noel.js", font=TITLE, fill="#d2bdc9")
    d.line((24, 63, 225, 63), fill="#30232e")
    d.line((24, 63, 91, 63), fill="#a4778d")
    active = max(i for i, (s, _, line) in enumerate(rows) if s <= t and line)
    for i, (start, duration, line) in enumerate(rows):
        if t < start:
            continue
        y = 79 + 19 * i
        n = int(len(line) * np.clip((t - start) / duration, 0, 1)) if duration else len(line)
        d.text(
            (39, y + 1),
            str(i + 1),
            font=SMALL,
            fill="#ab8099" if i == active else "#59545e",
            anchor="ra",
        )
        if i == active:
            d.line((22, y, 22, y + 13), fill="#efa6c6", width=2)
        x = 48
        for token in re.findall(r'//.*|"[^"]*"?|\w+|\s+|.', line[:n]):
            c = "#c3b8c1"
            if token.startswith("//"):
                c = "#948594"
            elif token.startswith('"'):
                c = "#debbad"
            elif token in ("await", "const", "new"):
                c = "#d795bc"
            elif token.isalpha() and "(" in line[line.find(token) + len(token) :][:1]:
                c = "#b4d3d3"
            d.text((x, y), token, font=MONO, fill=c)
            x += MONO.getlength(token)
        if i == active and (n < len(line) or int(t * 2.5) % 2 == 0):
            d.line((x + 2, y + 2, x + 2, y + 13), fill="#f5c5db")
