粉色粒子圣诞树 · 动画合成
用 Python 逐帧合成一支 约 20 秒、1920 × 1080、30 fps 的有声视频：粒子从礼盒升起聚成圣诞树，丝带绕树一圈，树顶亮起爱心，右侧手写祝福逐行写出。全程离线渲染，不需要剪辑软件。
本项目是二次开发：动画设计取自一段开源模板，我完成了配置化改造、FFmpeg 版本适配、参数调试与批量出片。
效果
项目
规格
分辨率
1920 × 1080（16:9）
帧率 / 时长
30 fps / 20.07 s（602 帧）
编码
H.264（yuv420p，bt709）+ AAC 立体声
体积
约 15 MB
技术栈
- Python 3.10+ —— 主语言
- Pillow —— 逐帧图像合成、文字蒙版、圆角与头像绘制
- NumPy —— 粒子系统与遮罩运算
- imageio-ffmpeg —— 调用 FFmpeg 编码 H.264、直通封装原配乐
实现要点
1. 分层合成
每一帧由「星空底色 → 开场粒子轨迹 → 成树纹理 → 丝带 → 树顶爱心 → 文字」六层依次叠加，screen 混合模式保证亮部叠加自然。
2. 开场与正片衔接
前 254 帧（约 8.47 秒）读取 assets/opening.mp4 的原始粒子轨迹，用 FFmpeg 以 rawvideo 管道逐帧送入，避免中间落盘；第 254 帧之后切换为程序生成的旋转与丝带动画。
3. 手写祝福排版
lettering.py 负责折行与逐字写出动画：按标点优先断行，字号超出可用高度时自动降级；text_effect 支持 write（逐字写出）/ fade（逐行淡入）/ instant（整体出现）。
4. 配置化出片
所有可变项收敛到 config.json：收件人、祝福语、配色（枝叶 / 丝带 / 爱心 / 三组文字）、字号、文字动效、是否显示左侧代码面板。换一个人只需要复制一份配置改两个字段。
5. FFmpeg 版本适配
新版 FFmpeg 9 移除了 -vsync 参数，原实现读取开场素材时会直接报错。已改为等价的 -fps_mode passthrough（FFmpeg 5.1+ 通用），兼容新旧版本。
运行
pip install -r star-tree-source/requirements.txt

cd star-tree-source

# 先出第 17 秒静帧，检查配色与文字排版
python render.py --preview 17

# 再出完整视频
python render.py --output "圣诞树.mp4"

# 用另一份配置出片（多收件人场景）
python render.py --config config_xiaoxue.json --output "小雪.mp4"
配置项
键
说明
recipient
收件人名字，TO: 前缀自动添加
wish
祝福语，长句自动折行，\n 手动换行
title
右上角标题，可填空字符串隐藏
tree_color / ribbon_color / heart_color
配色，original 保留原图色，也可填 #RRGGBB
text_effect
write / fade / instant
wish_size
正文字号 14–26
show_code
是否显示左侧逐行打出的代码面板
目录结构
star-tree-source/
├── render.py        # 命令行入口，逐帧合成并交给 FFmpeg 编码
├── scene.py         # 时间轴、星空底色、左侧代码面板
├── ribbon.py        # 从树图中分离枝叶与灯带，生成绕树轨迹
├── animation.py     # 成树运动、雪粒、爱心、旋转与后排枝叶
├── palette.py       # 配色替换
├── lettering.py     # 祝福语排版与出现动画
├── config.json      # 出片配置
└── assets/          # 字体、配乐、开场素材、树图纹理
素材说明
- 中文手写字体：Ma Shan Zheng，遵循 SIL Open Font License（见 assets/OFL.txt）
- 配乐：随包提供的 assets/music.m4a，AAC 编码，渲染时直接封装不重新编码
- 开场素材 assets/opening.mp4 为无声动画，提供前 8.47 秒的粒子运动
License
代码以 MIT 许可发布；字体与音乐素材遵循各自原始许可，请勿用于商业分发。
