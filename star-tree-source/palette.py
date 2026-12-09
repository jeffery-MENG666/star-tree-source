"""给各发光层独立换色，保留接近白色的高光和黑色夜空。"""

import re
import numpy as np
from PIL import Image, ImageFilter


def rgb(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"颜色请写成 #RRGGBB，例如 #79CAFF，当前值为 {value!r}")
    return tuple(bytes.fromhex(value[1:]))


def lookup(value):
    target = [v / 255 for v in rgb(value)]

    def grade(r, g, b):
        hi, lo = max(r, g, b), min(r, g, b)
        weight = min(1.0, max(0.0, (hi - 0.04) * 9))
        chroma = min(0.98, 0.60 + 0.95 * (hi - lo) / (hi + 0.05))
        chroma *= 1 - max(0.0, (lo - 0.58) / 0.42)
        return tuple(
            old * (1 - weight) + weight * hi * (1 - chroma + chroma * tone)
            for old, tone in zip((r, g, b), target)
        )

    return ImageFilter.Color3DLUT.generate(33, grade)


class Palette:
    def __init__(self, config):
        self.layers = {}
        for key in ("tree", "ribbon", "heart"):
            value = config[key + "_color"]
            if key != "tree" and value == "tree":
                self.layers[key] = self.layers["tree"]
            else:
                self.layers[key] = None if value == "original" else lookup(value)

    def image(self, image, key):
        table = self.layers[key]
        return image if table is None else image.filter(table)

    def array(self, values, key):
        if self.layers[key] is None:
            return values
        image = Image.fromarray(np.uint8(np.clip(values, 0, 255)))
        return np.asarray(self.image(image, key), np.float32)
