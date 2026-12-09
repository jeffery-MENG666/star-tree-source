"""夜空粒子、固定的爱心，以及带后排枝叶的缓慢旋转。"""

import math
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scene import (
    W,
    H,
    NIGHT,
    FPS,
    OPENING_FRAMES,
    geometry,
    smooth,
    screen,
    code,
    CODE,
    RIBBON_START,
    RIBBON_END,
    WRITE_START,
)
from ribbon import BEGIN, END, Tree, Garland
from palette import Palette

TAU = 2 * math.pi
FAST_END = 11.60  # phase origin of the original twinkle pattern
PEAK = round(geometry(7.5)[0])
FLOOR = 533


def grit(x, y, lum):
    """Subpixel distribution lets the small snow grains drift without popping."""
    x = np.clip(x, 0.01, W - 2.01)
    y = np.clip(y, 0.01, H - 2.01)
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = x - ix, y - iy
    base = ix + iy * W
    dest = np.concatenate((base, base + 1, base + W, base + W + 1))
    wt = np.concatenate(
        ((1 - fx) * (1 - fy) * lum, fx * (1 - fy) * lum, (1 - fx) * fy * lum, fx * fy * lum)
    )
    return np.bincount(dest, weights=wt, minlength=W * H).reshape(H, W)


class NightAir:
    def __init__(self):
        rng = np.random.default_rng(20261225)
        n = 2400
        self.x = rng.uniform(0, W, n)
        self.y = rng.uniform(0, H, n)
        self.z = rng.beta(1.15, 2.0, n)
        self.phase = rng.uniform(0, TAU, n)
        self.freq = rng.uniform(0.32, 0.84, n)
        self.brightness = rng.uniform(24, 142, n) * (0.57 + 0.85 * self.z)
        # A broad field of fine powder sits low in the shot like the reference.
        n = 12000
        a = rng.uniform(0, TAU, n)
        r = rng.uniform(0.15, 1, n) ** 0.73
        self.angle = a
        self.radius = r
        self.scatter = rng.normal(0, 1, n) * (2 + r * 9)
        self.glight = rng.lognormal(2.78, 0.69, n).clip(3, 115)
        self.gphase = rng.uniform(0, TAU, n)
        yy, xx = np.ogrid[:H, :W]
        tree_width = np.clip((yy - 86) * 0.435, 0, 194)
        mask = (
            smooth((tree_width + 8 - abs(xx - 512)) / 12)
            * smooth((yy - 72) / 20)
            * smooth((552 - yy) / 22)
        )
        self.sky_mask = (1 - 0.98 * mask).astype(np.float32)
        self.ground_mask = self.sky_mask * smooth((yy - 398) / 80)
        self.ground_mask *= smooth((abs(xx - 512) - 64) / 90) * 0.64 + 0.36
        self.text_quiet = 1 - 0.69 * np.exp(-(((xx - 166) / 163) ** 4) - ((yy - 127) / 110) ** 4)
        self.text_quiet *= 1 - 0.58 * np.exp(-(((xx - 161) / 155) ** 4) - ((yy - 370) / 162) ** 4)

    def draw(self, im, t):
        level = float(smooth((t - 7.03) / 2.0))
        if level <= 0:
            return
        x = (
            self.x
            + (1.2 + 9 * self.z) * np.sin(t * self.freq * 0.48 + self.phase)
            + t * (0.9 + 3 * self.z)
        ) % W
        y = (self.y + t * (2.9 + 19.3 * self.z**1.3)) % H
        pulse = 0.58 + 0.42 * (0.5 + 0.5 * np.sin(self.phase + t * self.freq)) ** 1.4
        lum = self.brightness * pulse
        sky = grit(x, y, lum * 1.72)
        # Larger, softly focused flakes move a little faster in the foreground.
        layer = Image.new("L", (W, H))
        d = ImageDraw.Draw(layer)
        for i in np.flatnonzero(self.z > 0.47):
            px, py = x[i], y[i]
            rad = 0.46 + 2.2 * (self.z[i] - 0.47)
            d.ellipse((px - rad, py - rad, px + rad, py + rad), fill=min(212, int(lum[i] * 1.21)))
        sky += np.asarray(layer.filter(ImageFilter.GaussianBlur(0.53)))
        sky *= self.sky_mask * self.text_quiet * level
        a = self.angle + t * 0.013
        gx = 512 + self.radius * 699 * np.cos(a)
        gy = (
            547
            + self.radius * 100 * np.sin(a)
            + self.scatter
            + self.radius * 8 * np.sin(4 * a - self.radius * 7)
        )
        fits = (gx >= 0) & (gx < W - 1) & (gy >= 0) & (gy < H - 1)
        energy = self.glight * (0.60 + 0.40 * np.sin(self.gphase + t * 0.68) ** 2)
        floor = (
            grit(gx[fits], gy[fits], energy[fits] * 2.1)
            * self.ground_mask
            * self.text_quiet
            * level
        )
        rgb = np.stack(
            (sky + floor, sky * 0.93 + floor * 0.78, sky * 0.98 + floor * 0.75), axis=-1
        )
        im.paste(ImageChops.screen(im, Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))))


class Heart:
    def __init__(self):
        rng = np.random.default_rng(246)
        n = 1640
        a = rng.uniform(0, TAU, n)
        r = np.where(
            rng.random(n) < 0.51, rng.normal(0.96, 0.035, n), np.sqrt(rng.random(n)) * 0.92
        )
        self.x = 44 + 1.73 * (16 * np.sin(a) ** 3) * r
        self.y = (
            40
            - 1.56 * (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) * r
        )
        self.rad = rng.uniform(0.29, 0.82, n)
        self.lum = rng.uniform(0.52, 0.94, n)
        self.phase = rng.uniform(0, TAU, n)
        self.rate = rng.uniform(2.4, 5.1, n)
        self.tint = rng.uniform(0, 1, n)
        self.jewels = [(21, 25, 0.3), (61, 22, 2.4), (65, 36, 4.3), (34, 53, 1.4), (44, 62, 5.3)]

    def draw(self, im, t, colors, dy=0):
        if t < FAST_END:
            return
        pulse = (0.5 + 0.5 * np.cos(self.phase + t * self.rate)) ** 7
        bright = np.minimum(1, self.lum * (0.80 + 0.44 * pulse))
        ink = np.uint8(
            np.stack(
                (
                    255 * bright,
                    (126 + 83 * self.tint + 24 * pulse) * bright,
                    (193 + 42 * self.tint + 18 * pulse) * bright,
                ),
                axis=-1,
            ).clip(0, 255)
        )
        tile = Image.new("RGB", (88 * 3, 82 * 3))
        d = ImageDraw.Draw(tile)
        for i in range(len(self.x)):
            px, py = self.x[i] * 3, self.y[i] * 3
            rad = self.rad[i] * 3
            d.ellipse((px - rad, py - rad, px + rad, py + rad), fill=tuple(ink[i]))
        tile = tile.resize((88, 82), Image.Resampling.LANCZOS)
        tile = ImageChops.add(
            tile, tile.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: int(v * 0.69))
        )
        d = ImageDraw.Draw(tile)
        for px, py, offset in self.jewels:
            a = (0.5 + 0.5 * math.cos((t - FAST_END) * 2.75 + offset)) ** 14 * float(
                smooth((t - 12.0) / 0.60)
            )
            if a > 0.08:
                for j in range(1, 9):
                    k = a * (1 - j / 9) ** 1.35
                    col = tuple(round(c * k) for c in (255, 231, 244))
                    for sx, sy in ((j, 0), (-j, 0), (0, j), (0, -j)):
                        point = (px + sx, py + sy)
                        old = tile.getpixel(point)
                        d.point(point, fill=tuple(max(c, v) for c, v in zip(col, old)))
                if a > 0.47:
                    d.point((px, py), fill=(255, 251, 253))
        reveal = float(smooth((t - FAST_END) / 0.46))
        if reveal < 1:
            tile = tile.point(lambda v: round(v * reveal))
        screen(im, colors.image(tile, "heart"), (468, 40 + dy))


class Animation:
    def __init__(self, config):
        self.colors = Palette(config)
        self.show_code = config["show_code"]
        self.code_rows = list(CODE)
        if config["title"] != "Merry Christmas":
            self.code_rows[-1] = (WRITE_START, 0.85, "write(greeting);")
        self.air = NightAir()
        self.heart = Heart()
        self.tree = Tree()
        self.garland = Garland(self.tree, self.colors)
        self.needles = self.garland.crown(0)
        self.height_scale = (FLOOR - PEAK) / (FLOOR - self.tree.tip)
        yy, xx = np.ogrid[: NIGHT.height, : NIGHT.width]
        self.air.text_quiet *= 1 - 0.68 * np.exp(
            -(((xx - 837) / 177) ** 4) - ((yy - 239) / 164) ** 4
        )
        self.prepare_rotation()

    def prepare_rotation(self):
        self.texture = np.asarray(self.tree.crown)
        height, width = self.texture.shape[:2]
        self.y, x = np.indices((height, width), dtype=np.float32)
        self.cx = width // 2
        # Measure each bough's actual span, including its flared lower edge.
        intensity = self.tree.crown.convert("L").filter(ImageFilter.GaussianBlur(1.5))
        lit = np.asarray(intensity) > 14
        span = np.maximum(2, np.max(lit * np.abs(x - self.cx), axis=1))
        self.radius = (
            np.convolve(np.pad(span, 2, mode="edge"), [1, 2, 3, 2, 1], "valid")[:, None] / 9
        )
        self.x = x
        self.u = np.clip((x - self.cx) / self.radius, -1, 1)
        self.phi = np.arcsin(self.u)
        self.depth = np.cos(self.phi)
        # Back boughs use the unlit needle plate so the ribbon appears only
        # on the front surface. Keep a feathered, tiered photographic outline.
        self.back_needles = np.asarray(self.needles)
        softness = self.needles.convert("L").filter(ImageFilter.GaussianBlur(3.6))
        silhouette = np.asarray(softness, np.float32)
        self.back_edge = smooth((np.maximum(silhouette, silhouette[:, ::-1]) - 2) / 20)
        self.back_edge *= smooth((height - 12 - self.y) / 12)

    @staticmethod
    def sample(texture, sx, sy):
        h, w = texture.shape[:2]
        sx, sy = np.clip(sx, 0, w - 1.001), np.clip(sy, 0, h - 1.001)
        x0, y0 = sx.astype(int), sy.astype(int)
        fx, fy = (sx - x0)[:, :, None], (sy - y0)[:, :, None]
        a = texture[y0, x0] * (1 - fx) + texture[y0, x0 + 1] * fx
        b = texture[y0 + 1, x0] * (1 - fx) + texture[y0 + 1, x0 + 1] * fx
        return a * (1 - fy) + b * fy

    def turned(self, t):
        age = max(0.0, t - RIBBON_END)
        angle = math.radians(3.9) * (age - 0.7 * (1 - math.exp(-age / 0.7)))
        if angle < 0.0001:
            return self.tree.crown
        # Inverse-project the original glitter onto elliptical branch sections.
        # A little vertical parallax distinguishes near needles from the far side.
        # Pin the two grazing longitudes to the photographic outline. This
        # compresses receding needles instead of stretching the last texel.
        turn = math.sin(angle)
        source_u = (self.u - turn) / (1 - self.u * turn)
        sx = self.x + self.radius * (source_u - self.u)
        sy = self.y + 0.085 * self.radius * (np.sqrt(np.maximum(0, 1 - source_u**2)) - self.depth)
        rgb = self.sample(self.texture, sx, sy)
        # As the left side turns into view, reveal staggered boughs from the
        # opposite side underneath it. Their parallax is slower than the front.
        bx = self.cx - 0.80 * (self.x - self.cx) - self.radius * (0.10 + 0.24 * turn)
        by = (
            self.y
            + 7
            + 0.042 * self.radius * (1 - self.depth)
            + 2.2 * np.sin(self.y / 33 + angle)
        )
        rear = self.sample(self.back_needles, bx, by)
        reveal = self.back_edge * smooth(turn / 0.37) * smooth((0.13 - self.u) / 0.72)
        # Thin bright sprigs transmit the rear light, dense sprigs occlude it.
        transmission = (1 - rgb.max(axis=2) / 255) ** 1.55
        rgb += rear * (reveal * transmission * 0.97)[:, :, None]
        blend = float(smooth(age / 0.65))
        return Image.fromarray(
            np.uint8(np.clip(rgb * blend + self.texture * (1 - blend), 0, 255))
        )

    def settled(self, t):
        im = NIGHT.copy()
        clock = BEGIN + (t - RIBBON_START) * (END - BEGIN) / (RIBBON_END - RIBBON_START)
        if clock < BEGIN:
            layer = self.needles
        elif clock <= END + 0.65:
            layer = self.garland.crown(clock)
            sparks = Image.new("RGB", NIGHT.size)
            self.garland.leader(sparks, clock)
            x, y = self.tree.xy
            layer = layer.copy()
            trail = sparks.crop((x, y, x + layer.width, y + layer.height))
            screen(layer, self.colors.image(trail, "ribbon"), (0, 0))
        else:
            layer = self.turned(t)
        layer = layer.resize(
            (layer.width, round(layer.height * self.height_scale)), Image.Resampling.LANCZOS
        )
        screen(im, layer, (self.tree.xy[0], PEAK))
        # The gift and floor are a separate plate, pinned to their original base.
        screen(im, self.tree.floor, self.tree.floor_xy)
        return im

    def growth(self, raw, t):
        frame = Image.frombytes("RGB", NIGHT.size, raw)
        frame = self.colors.image(frame, "tree")
        tip = geometry(t)[0]
        if t > 7.5:
            # Invert the original camera's vertical pullback about the tree base.
            factor = (FLOOR - tip) / (FLOOR - PEAK)
            box = (304, 0, 721, FLOOR)
            crop = frame.crop(box)
            frame.paste(
                crop.transform(
                    crop.size,
                    Image.Transform.AFFINE,
                    (1, 0, 0, 0, factor, FLOOR * (1 - factor)),
                    Image.Resampling.BICUBIC,
                ),
                box,
            )
        return frame

    def frame(self, raw, i):
        t = i / FPS
        if i < OPENING_FRAMES:
            im = self.growth(raw, t)
            if t > 8.16:
                im = Image.blend(im, self.settled(t), float(smooth((t - 8.16) / 0.30)))
        else:
            im = self.settled(t)
        self.air.draw(im, t)
        if self.show_code:
            code(im, t, self.code_rows)
        self.heart.draw(
            im, t - RIBBON_END + FAST_END, self.colors, dy=PEAK - round(self.tree.tip)
        )
        return im
