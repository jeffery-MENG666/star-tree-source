"""从原图分离枝叶和灯带，并按螺旋轨迹逐点点亮灯带。"""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from scene import ASSETS, geometry, screen, smooth

SCALE, ORIGIN = 0.603, 38
# Internal path clock. The final film maps this onto 9.0–10.5 seconds.
BEGIN, END = 9.12, 16.3


class Artwork:
    def __init__(self):
        original = Image.open(ASSETS / "pink-tree.png").convert("RGB")
        self.x0, self.y0 = 294, 86
        width, height = 436, 452
        yy, xx = np.indices((height, width), dtype=np.float32)
        u = (xx + self.x0 - 512) / SCALE + 836
        v = (yy + self.y0 - ORIGIN) / SCALE
        rgb = np.asarray(
            original.transform(
                (width, height),
                Image.Transform.AFFINE,
                (
                    1 / SCALE,
                    0,
                    836 + (self.x0 - 512) / SCALE,
                    0,
                    1 / SCALE,
                    (self.y0 - ORIGIN) / SCALE,
                ),
                resample=Image.Resampling.BICUBIC,
            )
        ).astype(np.float32)
        canopy = smooth((59 + 0.384 * v - np.abs(u - 836)) / 16) * smooth((v - 77) / 10)
        canopy *= smooth((805 - v) / 17)
        self.rgb = rgb * canopy[:, :, None]
        # The floor and present are from the same original to retain the familiar ending.
        floor = np.asarray(
            original.crop((0, 776, 1672, 941)).resize((1008, 99), Image.Resampling.LANCZOS)
        ).astype(np.float32)
        gy, gx = np.indices(floor.shape[:2])
        fm = smooth(gy / 17) * smooth((99 - gy) / 17) * smooth(gx / 55) * smooth((1008 - gx) / 55)
        self.floor = Image.fromarray(np.uint8(floor * fm[:, :, None]))
        self.floor_xy = (8, round(ORIGIN + 776 * SCALE))


class Tree:
    def __init__(self):
        art = Artwork()
        self.tip = geometry(11)[0]
        self.scale = (533 - self.tip) / (514 - 86)
        w = round(art.rgb.shape[1] * 0.94)
        h = round(art.rgb.shape[0] * self.scale)
        self.xy = (512 - w // 2, round(self.tip))
        photo = Image.fromarray(np.uint8(np.clip(art.rgb, 0, 255)))
        self.crown = photo.resize((w, h), Image.Resampling.LANCZOS)
        self.floor = art.floor.resize(
            (948, round(art.floor.height * self.scale)), Image.Resampling.LANCZOS
        )
        self.floor = self.floor.point(lambda v: round(v * 0.87))
        self.floor_xy = (38, round(self.tip + (art.floor_xy[1] - 86) * self.scale))


FRONTS = [
    [
        (48, 396),
        (51, 385),
        (58, 369),
        (74, 356),
        (99, 346),
        (126, 336),
        (153, 326),
        (183, 320),
        (214, 315),
        (242, 311),
        (269, 303),
        (290, 293),
        (302, 281),
    ],
    [
        (85, 272),
        (99, 260),
        (123, 247),
        (153, 239),
        (189, 233),
        (221, 228),
        (250, 221),
        (269, 212),
        (277, 202),
    ],
    [
        (122, 190),
        (136, 179),
        (151, 168),
        (179, 160),
        (207, 155),
        (230, 150),
        (249, 143),
        (259, 134),
    ],
    [(152, 117), (163, 106), (185, 96), (207, 90), (224, 85), (238, 78)],
    [(164, 69), (178, 58), (197, 51), (211, 45), (225, 39), (230, 34)],
    [(183, 33), (190, 27), (201, 22), (214, 14), (212, 9), (205, 3)],
]


def blurred(field, r):
    if field.ndim == 3:
        return np.stack([blurred(field[:, :, k], r) for k in range(3)], axis=2)
    return np.asarray(
        Image.fromarray(np.uint8(np.clip(field, 0, 255))).filter(ImageFilter.GaussianBlur(r)),
        np.float32,
    )


def spline(points):
    p = np.asarray(points, float)
    ext = np.vstack((p[0], p, p[-1]))
    pieces = []
    for i in range(len(p) - 1):
        a, b, c, d = ext[i : i + 4]
        u = np.linspace(0, 1, max(4, round(np.linalg.norm(c - b) * 1.6)), endpoint=False)[:, None]
        pieces.append(
            0.5
            * (
                2 * b
                + (-a + c) * u
                + (2 * a - 5 * b + 4 * c - d) * u * u
                + (-a + 3 * b - 3 * c + d) * u**3
            )
        )
    return np.vstack([*pieces, p[-1]])


def separate(crown):
    original = np.asarray(crown, dtype=np.float32)
    hh, ww = original.shape[:2]
    y, x = np.indices((hh, ww), dtype=np.float32)
    red = blurred(np.maximum(original[:, :, 0] - original[:, :, 1], 0), 2.1)
    intensity = blurred(original.mean(axis=2), 2.8)
    ridges = red + 0.18 * intensity
    paths = []
    for knots in FRONTS:
        p = spline(knots)
        tan = np.gradient(p, axis=0)
        norm = np.column_stack((-tan[:, 1], tan[:, 0]))
        norm /= np.maximum(0.001, np.linalg.norm(norm, axis=1, keepdims=True))
        offsets = np.arange(-7, 8)
        samples = p[:, None, :] + norm[:, None, :] * offsets[None, :, None]
        ix = np.clip(samples[:, :, 0].round().astype(int), 0, ww - 1)
        iy = np.clip(samples[:, :, 1].round().astype(int), 0, hh - 1)
        weight = np.exp(
            (ridges[iy, ix] - ridges[iy, ix].max(1)[:, None]) / 10 - ((offsets / 7) ** 2)
        )
        adjustment = (weight * offsets).sum(1) / weight.sum(1)
        adjustment = np.convolve(np.pad(adjustment, 9, mode="edge"), np.ones(19) / 19, "valid")
        paths.append(p + norm * adjustment[:, None])
    # Seed the path at the gift bow. Draw the far side of each turn behind the foliage.
    sections = []
    vis = []

    def append(points, visible):
        sections.append(points)
        vis.append(np.full(len(points), visible, dtype=float))

    append(
        spline([(205, 431), (216, 422), (155, 415), (87, 411), (53, 407), tuple(paths[0][0])]),
        0.32,
    )
    for j, p in enumerate(paths):
        append(p, 1)
        if j + 1 < len(paths):
            a, b = p[-1], paths[j + 1][0]
            span = a[0] - b[0]
            mid = (a + b) / 2
            back = spline([a, a + [0.035 * span, -5], mid + [0, -6], b + [-0.035 * span, 4], b])
            append(back, 0.12)
    p = np.vstack(sections)
    visibility = np.concatenate(vis)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    keep = np.r_[True, np.diff(lengths) > 0.08]
    p, visibility, lengths = p[keep], visibility[keep], lengths[keep]
    step = np.linspace(0, lengths[-1], round(lengths[-1] / 0.75))
    p = np.column_stack([np.interp(step, lengths, p[:, j]) for j in range(2)])
    visibility = np.interp(step, lengths, visibility)
    visibility = np.convolve(np.pad(visibility, 7, mode="edge"), np.ones(15) / 15, "valid")
    speed = 0.57 + 0.43 * np.clip(p[:, 1] / 410, 0, 1)
    clock = np.r_[0, np.cumsum(np.diff(step) / speed[1:])]
    clock = BEGIN + (END - BEGIN) * clock / clock[-1]
    # Replace both the hot pink cores and their diffuse halos. Sample intact
    # needles on either side for missing texture, retaining the source silhouette.
    dist = np.full((hh, ww), 1e6, np.float32)
    idx = np.zeros((hh, ww), np.int32)
    for k in range(0, len(p), 2):
        if visibility[k] < 0.50:
            continue
        ds = (x - p[k, 0]) ** 2 + (y - p[k, 1]) ** 2
        near = ds < dist
        idx[near] = k
        dist = np.minimum(dist, ds)
    dist = np.sqrt(dist)
    width = 4.5 + 9.3 * np.clip(p[idx, 1] / 400, 0, 1) ** 0.7
    mask = 1 - smooth((dist / width - 0.8) / 1.16)
    good = 1 - smooth((mask - 0.015) / 0.20)
    # Normalized convolution estimates the unlit neighbourhood; donor patches
    # supply resolved, high-frequency needles instead of a blurred replacement.
    micro = blurred(original, 4)
    support = smooth((blurred(original.mean(2), 1.8) - 3) / 33)
    donors = good * support
    coverage = blurred(donors * 255, 12) / 255
    broad = (
        blurred(original * donors[:, :, None], 24)
        / np.maximum(0.03, blurred(donors * 255, 24) / 255)[:, :, None]
    )
    bulk = blurred(original * donors[:, :, None], 12) / np.maximum(0.025, coverage)[:, :, None]
    blend = smooth((coverage - 0.045) / 0.12)[:, :, None]
    bulk = bulk * blend + broad * (1 - blend)
    nx = np.zeros((hh, ww), int)
    ny = nx.copy()
    best = np.full((hh, ww), 1e6)
    for offset in (-18, 20, -26, 31, -37, 44, -49, 55, -65, 69):
        sy = np.clip(
            (y + offset * (0.40 + 0.64 * y / 400) + 2 * np.sin(x * 0.075)).round().astype(int),
            0,
            hh - 1,
        )
        sx = np.clip(
            (205 + (x - 205) * (26 + sy * 0.47) / (26 + y * 0.47) + 3 * np.sin(y * 0.09))
            .round()
            .astype(int),
            0,
            ww - 1,
        )
        cost = (
            mask[sy, sx] * 170 + abs(offset) * 0.23 + abs(micro[sy, sx, 0] - bulk[:, :, 0]) * 0.09
        )
        cost += support * (1 - support[sy, sx]) * 105
        take = cost < best
        ny[take], nx[take] = sy[take], sx[take]
        best = np.minimum(best, cost)
    texture = np.clip((original[ny, nx] + 8) / (micro[ny, nx] + 8), 0.14, 3.8)
    fill = np.clip(bulk * texture * support[:, :, None], 0, 255)
    clean = original * (1 - mask[:, :, None]) + fill * mask[:, :, None]
    return original, clean, p, visibility, clock, idx, dist


class Garland:
    def __init__(self, tree, colors):
        self.tree = tree
        self.original, self.clean, self.p, self.vis, self.clock, idx, dist = separate(tree.crown)
        # Separate the ribbon on the pink original before changing hues.
        self.clean = colors.array(self.clean, "tree")
        needles = colors.array(self.original, "tree")
        bands = colors.array(self.original, "ribbon")
        width = 4.5 + 9.3 * np.clip(self.p[idx, 1] / 400, 0, 1) ** 0.7
        influence = (1 - smooth((dist / width - 0.45) / 1.12))[:, :, None]
        self.original = needles + (bands - needles) * influence
        self.tree.crown = Image.fromarray(np.uint8(self.original))
        self.tree.floor = colors.image(tree.floor, "tree")
        rng = np.random.default_rng(611)
        self.start = self.clock[idx] + 0.015 + dist * 0.003 + rng.uniform(0, 0.17, idx.shape)
        self.formation = 0.10 + rng.uniform(0, 0.19, idx.shape)
        ids = np.sort(rng.integers(0, len(self.p), 12500))
        tangent = np.gradient(self.p, axis=0)
        tangent /= np.maximum(0.001, np.linalg.norm(tangent, axis=1)[:, None])
        normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
        width = 1.1 + 3.2 * np.clip(self.p[ids, 1] / 400, 0, 1)
        pts = self.p[ids] + normal[ids] * rng.normal(0, 1.0, len(ids))[:, None] * width[:, None]
        pts += tangent[ids] * rng.normal(0, 0.8, len(ids))[:, None]
        self.x = pts[:, 0]
        self.y = pts[:, 1]
        self.wake = self.clock[ids]
        self.power = rng.uniform(0.35, 1, len(ids)) * (0.13 + 0.87 * self.vis[ids])

    def crown(self, t):
        if t < BEGIN:
            return Image.fromarray(np.uint8(np.clip(self.clean, 0, 255)))
        if t > END + 0.65:
            return self.tree.crown
        grow = smooth((t - self.start) / self.formation)
        field = self.clean + (self.original - self.clean) * grow[:, :, None]
        return Image.fromarray(np.uint8(np.clip(field, 0, 255)))

    def leader(self, im, t):
        if t < BEGIN or t > END + 0.55:
            return
        # A moving cluster of discrete grains. The actual enduring ribbon is
        # the source's luminous particle field, restored directly in crown().
        a, b = np.searchsorted(self.wake, [t - 0.78, t], side="right")
        crop = Image.new("RGB", self.tree.crown.size)
        d = ImageDraw.Draw(crop)
        gain = self.power[a:b] * (1 - smooth((t - self.wake[a:b]) / 0.78))
        for xx, yy, v in zip(self.x[a:b], self.y[a:b], gain):
            if v > 0.07:
                d.point((xx, yy), fill=tuple(round(c * v) for c in (255, 150, 208)))
        glow = crop.filter(ImageFilter.GaussianBlur(1.65)).point(lambda x: round(x * 0.85))
        screen(im, ImageChops.add(crop, glow), self.tree.xy)
        pos = [np.interp(t, self.clock, self.p[:, j]) for j in (0, 1)]
        pos = np.array(pos) + self.tree.xy
        vis = 0.36 + 0.64 * np.interp(t, self.clock, self.vis)
        fade = 1 - float(smooth((t - END) / 0.48))
        r = 20
        yy, xx = np.ogrid[-r : r + 1, -r : r + 1]
        rr = xx * xx + yy * yy
        energy = np.exp(-rr / 57) * 0.65 + np.exp(-rr / 7) * 0.86
        patch = np.uint8(np.clip(energy[:, :, None] * [255, 186, 224] * vis * fade, 0, 255))
        screen(im, Image.fromarray(patch), tuple(np.rint(pos - r).astype(int)))
        if vis * fade > 0.53:
            x, y = pos
            ImageDraw.Draw(im).ellipse((x - 1.3, y - 1.3, x + 1.3, y + 1.3), fill="#fff5fa")
