# 粉色粒子圣诞树动画

用 Python 逐帧合成一支约 20 秒的有声 MP4。默认输出 1920 × 1080、16:9、30 帧/秒，附带立体声原配乐。安装依赖后可以离线运行。

## 运行

1. 完整解压，在 `render.py` 所在文件夹打开终端。推荐使用 64 位 Python 3.12。
2. 第一次使用时安装依赖。常见系统的 `imageio-ffmpeg` 安装包自带 FFmpeg。

   ```sh
   python -m pip install -r requirements.txt
   ```

3. 用文本编辑器修改 `config.json`，按 UTF-8 保存。先生成第 17 秒的静帧 `preview.png` 查看配色和文字排版。

   ```sh
   python render.py --preview 17
   ```

4. 生成完整视频。

   ```sh
   python render.py --output "小雪的圣诞树.mp4"
   ```

不指定 `--output` 时默认生成 `christmas.mp4`。重复使用同一路径会覆盖上次的结果。macOS 或 Linux 如使用 `python3`，将命令中的 `python` 替换成 `python3`。如果想保存多套配置，复制 `config.json` 为 `xiaoxue.json`，然后运行 `python render.py --config xiaoxue.json --output xiaoxue.mp4`。

## 换名字、配色和文字效果

在现有配置里修改对应值，保留其他键。颜色写成六位十六进制色值，如 `#77BFFF`。

| 配置项 | 用法 |
| --- | --- |
| `recipient` | 填名字，前缀 TO: 自动添加 |
| `wish` | 填祝福语，长句会自动折行。手动换行用 `\n` |
| `title` | 右上方标题。标题、姓名、正文都可以单独填空字符串来隐藏 |
| `tree_color` | 枝叶、开场光点和地面。默认 `original` 使用原图配色 |
| `ribbon_color`、`heart_color` | `tree` 跟随枝叶，`original` 使用原图粉色，也可分别填色值 |
| `name_color`、`wish_color`、`title_color` | 三组文字各自的颜色 |
| `text_effect` | `write` 从左向右写出，`fade` 逐行淡入，`instant` 在爱心亮起后一起显示 |
| `wish_size` | 正文字号，范围 14–26。长文会自动缩小，超出画面时程序会提示缩短 |
| `font`、`title_font` | 自定义字体路径，相对配置文件所在文件夹。建议使用覆盖所需字符的 TTF 或 OTF |
| `show_code` | `true` 显示左边逐行打出的代码，`false` 隐藏 |

例如，将 `tree_color` 改为 `#77BFFF`，`ribbon_color` 改为 `#FFC467`，`heart_color` 改为 `#FF76AC`，就能得到冰蓝树、金色丝带和粉色爱心。换色会保留白色亮点。

## 动画源码

- `scene.py` 定义时间点、星空底色和左侧代码。画面中的 `noel.js` 是动画文字，实际程序入口是 `render.py`。
- `ribbon.py` 从树图中分离枝叶和灯带。修改 `FRONTS` 可以调整绕树轨迹。
- `animation.py` 处理成树时的高度、雪粒、固定的爱心、旋转和后排枝叶。`Animation.turned` 中的 `3.9` 是旋转达到匀速后的每秒角度。
- `palette.py` 处理换色。`lettering.py` 控制祝福语排版、出现时间和动画。
- `render.py` 把各层画面合成到 1080p，交给 FFmpeg 编码为 H.264，并将随包提供的 AAC 音轨直接写入 MP4。

## 素材与还原范围

`assets/music.m4a` 从原视频提取，随动画从头播放，保留原速。音乐结束后画面继续约 0.3 秒。换配乐时，用另一份 AAC 编码的 M4A 文件替换它。超出动画长度的音频会截到片尾。

前 254 帧（约 8.47 秒）的礼盒、光轨和成树运动来自 `assets/opening.mp4`，是一段无声动画素材。其颜色可以调节，若要重做这段运动轨迹，需要替换素材或改写 `Animation.growth`。左侧代码全程重新绘制。

成树后以 `assets/pink-tree.png` 为纹理逐帧生成丝带、后排枝叶和旋转效果。天空粒子和爱心按固定随机种子生成。动画按原工程的 1024 × 576 坐标合成并放大，右侧文字按 1080p 绘制。

默认英文标题使用 `assets/title.png` 字形蒙版，可换色。修改标题文字后默认使用正文字体，也可通过 `title_font` 指定字体。中文手写字体为 Ma Shan Zheng，分发字体时请保留随附的 `assets/OFL.txt`。左侧等宽字体会随系统略有差异。
