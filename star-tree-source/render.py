"""命令行入口。安装依赖后运行 python render.py。"""

import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image

from animation import Animation
from lettering import Greeting
from scene import ASSETS, FPS, FRAMES, H, OPENING_FRAMES, W


def frames(animation, greeting, ffmpeg, first, stop):
    """开场读入原有粒子轨迹。每个时间点都重新绘制文字和对应的动画层。"""
    source = None
    try:
        if first < OPENING_FRAMES:
            source = subprocess.Popen(
                [
                    ffmpeg,
                    "-v",
                    "error",
                    "-i",
                    str(ASSETS / "opening.mp4"),
                    "-an",
                    "-vf",
                    f"trim=start_frame={first}:end_frame={min(stop, OPENING_FRAMES)}",
                    "-vsync",
                    "0",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-",
                ],
                stdout=subprocess.PIPE,
            )
        for i in range(first, stop):
            raw = None
            if i < OPENING_FRAMES:
                raw = source.stdout.read(W * H * 3)
                if len(raw) != W * H * 3:
                    raise RuntimeError("开场素材读取失败，请检查 assets/opening.mp4")
            frame = animation.frame(raw, i).resize((1920, 1080), Image.Resampling.LANCZOS)
            greeting.draw(frame, i / FPS)
            yield frame
    finally:
        if source:
            source.stdout.close()
            if source.poll() is None:
                source.terminate()
            source.wait()


def encode(sequence, path, exe):
    # Copy the bundled AAC without re-encoding. Keep the full animation even
    # when the last note ends before the final frame.
    cmd = [
        exe,
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1920x1080",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        str(ASSETS / "music.m4a"),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:a",
        "copy",
        "-t",
        f"{FRAMES / FPS:.6f}",
        "-vf",
        "scale=out_color_matrix=bt709",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-crf",
        "16",
        "-preset",
        "fast",
        "-threads",
        "6",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i, frame in enumerate(sequence, 1):
            proc.stdin.write(frame.tobytes())
            if i % 60 == 0:
                print(f"{i}/{FRAMES}", flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg 视频编码失败")


def main():
    parser = argparse.ArgumentParser(description="星雪圣诞树 · 1080p 原配乐动画")
    parser.add_argument("--config", type=Path, default=ASSETS.parent / "config.json")
    parser.add_argument("--output", type=Path, help="输出路径。视频用 .mp4，单帧用 .png")
    parser.add_argument("--preview", type=float, help="只保存指定秒数的画面，例如 17")
    options = parser.parse_args()
    preview = options.preview is not None
    if preview and not 0 <= options.preview < FRAMES / FPS:
        parser.error("预览时间请填 0 至 20 秒之间的数值")
    config = json.loads(options.config.read_text(encoding="utf-8-sig"))
    output = options.output or Path("preview.png" if preview else "christmas.mp4")
    if output.suffix.lower() != (".png" if preview else ".mp4"):
        parser.error("视频请保存为 .mp4，预览图请保存为 .png")
    if ASSETS in output.resolve().parents:
        parser.error("请选择 assets 之外的输出目录")
    greeting = Greeting(config, options.config.resolve().parent)
    animation = Animation(config)
    try:
        import imageio_ffmpeg
    except ImportError:
        exe = "ffmpeg"
    else:
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    first = min(round(options.preview * FPS), FRAMES - 1) if preview else 0
    sequence = frames(animation, greeting, exe, first, first + 1 if preview else FRAMES)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp) / output.name
        try:
            if preview:
                next(sequence).save(work)
            else:
                encode(sequence, work, exe)
            work.replace(output)
        finally:
            sequence.close()
    print(f"完成 {output.resolve()}")


if __name__ == "__main__":
    main()
