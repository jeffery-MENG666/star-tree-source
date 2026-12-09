"""在 1080p 画面上绘制标题、名字和祝福。"""

import re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from scene import ASSETS, WRITE_START, W, screen, smooth
from palette import rgb

S = 1920 / W


def wrap(text, face, width):
    """保留显式换行，长段落优先从标点或空格换行。"""
    lines = []
    for paragraph in text.splitlines():
        current = ""
        for piece in re.findall(r"[^，。！？、；,!?;\s]+[，。！？、；,!?;]*|\s+|.", paragraph):
            if current and face.getlength(current + piece) > width:
                lines.append(current.rstrip())
                current = ""
            for char in piece:
                if current and face.getlength(current + char) > width:
                    lines.append(current.rstrip())
                    current = ""
                if current or not char.isspace():
                    current += char
        lines.append(current.rstrip())
    return lines


def lettering(text, face):
    left, top, right, bottom = face.getbbox(text)
    mask = Image.new("L", (max(1, right - left), max(1, bottom - top)))
    ImageDraw.Draw(mask).text((-left, -top), text, font=face, fill=255)
    return mask


class Greeting:
    def __init__(self, config, folder):
        self.effect = config["text_effect"]
        if self.effect not in ("write", "fade", "instant"):
            raise ValueError("text_effect 只能是 write、fade 或 instant")
        hand = folder / config["font"] if config["font"] else ASSETS / "MaShanZheng-Regular.ttf"
        self.lines = []
        title = config["title"].strip()
        if title:
            if not config["title_font"] and title == "Merry Christmas":
                mask = Image.open(ASSETS / "title.png").convert("L")
            else:
                path = folder / config["title_font"] if config["title_font"] else hand
                mask = lettering(title, ImageFont.truetype(str(path), 220))
            self.add(mask, 670, 99, 330, 57, config["title_color"], 0, 1.45)
        name = re.sub(r"^to\s*[:：]\s*", "", config["recipient"].strip(), flags=re.I)
        if name:
            mask = lettering("TO:" + name, ImageFont.truetype(str(hand), 104))
            self.add(mask, 681, 178, 308, 30, config["name_color"], 1.48, 0.62, 4)
        if not 14 <= config["wish_size"] <= 26:
            raise ValueError("wish_size 请填 14 到 26 之间的整数")
        for size in range(config["wish_size"], 13, -1):
            face = ImageFont.truetype(str(hand), size * 4)
            lines = wrap(config["wish"].strip(), face, 306 * 4)
            if len(lines) * (size + 10) <= 230:
                break
        else:
            raise ValueError("祝福语过长，请缩短或减少换行")
        for index, text in enumerate(lines):
            if text:
                self.add(
                    lettering(text, face),
                    681,
                    228 + index * (size + 10),
                    308,
                    size + 3,
                    config["wish_color"],
                    2.16 + index * 0.32,
                    0.72,
                    4,
                )

    def add(self, mask, x, y, width, height, color, start, duration, supersampling=1):
        ratio = min(S / supersampling, S * width / mask.width, S * height / mask.height)
        size = (max(1, round(mask.width * ratio)), max(1, round(mask.height * ratio)))
        mask = mask.resize(size, Image.Resampling.LANCZOS)
        tile = Image.new("RGB", size)
        tile.paste(rgb(color), (0, 0, *size), mask)
        self.lines.append((tile, (round(x * S), round(y * S)), WRITE_START + start, duration))

    def draw(self, frame, t):
        if t < WRITE_START:
            return
        for tile, xy, start, duration in self.lines:
            if self.effect != "instant" and t < start:
                continue
            if self.effect != "instant" and t < start + duration:
                p = float(smooth((t - start) / duration))
                if self.effect == "fade":
                    tile = tile.point(lambda v: round(v * p))
                else:
                    y, x = np.ogrid[: tile.height, : tile.width]
                    amount = smooth(
                        (p * (tile.width + 32) - x + 0.13 * (tile.height / 2 - y) - 6) / 9
                    )
                    tile = Image.fromarray(np.uint8(np.asarray(tile) * amount[:, :, None]))
            screen(frame, tile, xy)
