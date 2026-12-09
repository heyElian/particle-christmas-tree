# 3D 粒子圣诞树 · 电影级转场

[中文](#中文) | [English](#english)

## 中文

一棵由数千颗粒子组成的 3D 圣诞树，四幕场景之间以电影级粒子形变转场，自动轮播。带举牌祝福，可以写上对方的名字，生成专属分享链接发给 TA。

**在线演示：[https://iosyy.cn](https://iosyy.cn)**（演示站节后可能关闭，源码在这里，随时可以自己跑）

![盛典烟花金树](docs/screenshots/finale.jpg)

### 四幕场景

1. **翡翠金星圣诞树** — Emerald & Gold Convergence
2. **赛博极光全息树** — Cyber Aurora Hologram
3. **螺旋星系解构** — Galaxy Vortex
4. **盛典烟花金树** — Grand Finale Blossom Tree

场景之间不是生硬切换，粒子会散开、流动、再聚合成下一棵树。默认自动轮播，也可以手动跳幕。

![翡翠金星圣诞树](docs/screenshots/emerald.jpg)

### 举牌祝福

树旁有一块小举牌，轮播祝福语。点举牌（或按 `T`）可以自定义：

- 填对方称呼，自动生成「XX 圣诞快乐 / XX 天天开心 / XX 平安顺遂」三连轮播
- 或者完全自定义多条文案，逗号分隔
- 一键复制专属分享链接，对方打开就是写给 TA 的祝福

![自定义举牌祝福](docs/screenshots/blessing.jpg)

### 玩法

- **旋转 / 缩放**：鼠标拖动或单指滑动旋转，滚轮或双指捏合缩放
- **放烟花**：点击空白处，或按 `F`
- **下一幕**：按 `N` / `→`，或点「下一幕转场」
- **雪花 / 粒子密度**：底部按钮循环切换档位
- **录制 5s**：网页版可录制 5 秒纯净动画视频，下载分享
- **隐藏界面**：按 `H`，只留树本身，适合截图录屏
- **重置视角**：按 `R`
- **中英切换**：右上角 `EN` 按钮

### 运行

#### 网页版（零依赖）

`static/index.html` 是单文件自包含页面，不依赖任何 CDN。直接用浏览器打开就能看，或者起个本地服务：

```bash
python3 web_server.py --open
# 默认 http://127.0.0.1:8080，可用 --host / --port 修改
```

`web_server.py` 只用 Python 标准库，不需要装任何东西，附带 `/health` 健康检查接口，部署到服务器也方便。

#### 桌面版（pygame）

```bash
pip install pygame-ce numpy
python3 christmas_tree.py --name 小美
# 或自定义举牌文案：
python3 christmas_tree.py --text "圣诞快乐,天天开心,平安顺遂"
```

### 项目结构

```
├── christmas_tree.py   # 桌面版（pygame-ce + numpy，2600 颗树粒子 + 雪花）
├── web_server.py       # 零依赖静态服务器（Python 标准库）
└── static/
    └── index.html      # 网页版（单文件，Canvas 粒子渲染）
```

### License

[MIT](LICENSE)

---

## English

A 3D Christmas tree made of thousands of particles, morphing between four cinematic scenes in an auto-playing show. It comes with a little blessing sign next to the tree — put someone's name on it and send them a personalized share link.

**Live demo: https://iosyy.cn** (the demo may go offline after the holidays — the source is here, run it yourself anytime)

![Grand Finale Blossom Tree](docs/screenshots/finale.jpg)

### Four scenes

1. **Emerald & Gold Convergence**
2. **Cyber Aurora Hologram**
3. **Galaxy Vortex**
4. **Grand Finale Blossom Tree**

Scenes don't hard-cut: particles scatter, flow, and reassemble into the next tree. Auto-play is on by default; you can also jump between scenes manually.

![Emerald & Gold Convergence](docs/screenshots/emerald.jpg)

### Blessing sign

A small sign beside the tree cycles through blessing messages. Click it (or press `T`) to customize:

- Enter a name and it auto-generates a rotating trio: "Merry Christmas, XX / Be happy every day, XX / Peace and joy, XX" (in Chinese)
- Or write your own messages, comma-separated
- Copy a personalized share link — whoever opens it sees the blessing written for them

![Customize the blessing sign](docs/screenshots/blessing.jpg)

### Controls

- **Rotate / zoom**: drag or swipe to rotate, scroll or pinch to zoom
- **Fireworks**: click empty space, or press `F`
- **Next scene**: press `N` / `→`, or use the button
- **Snow / particle density**: cycle through levels with the bottom buttons
- **Record 5s**: the web version can record a clean 5-second video to download and share
- **Hide UI**: press `H` — just the tree, perfect for screenshots
- **Reset view**: press `R`
- **Language**: `EN` toggle in the top-right corner

### Run it

#### Web version (zero dependencies)

`static/index.html` is a single self-contained page with no CDN dependencies. Open it directly in a browser, or serve it locally:

```bash
python3 web_server.py --open
# defaults to http://127.0.0.1:8080; use --host / --port to change
```

`web_server.py` uses only the Python standard library — nothing to install. It includes a `/health` endpoint, handy for deployment.

#### Desktop version (pygame)

```bash
pip install pygame-ce numpy
python3 christmas_tree.py --name Alex
# or custom sign messages:
python3 christmas_tree.py --text "Merry Christmas,Be happy,Peace and joy"
```

### Project structure

```
├── christmas_tree.py   # Desktop version (pygame-ce + numpy, 2600 tree particles + snow)
├── web_server.py       # Zero-dependency static server (Python stdlib only)
└── static/
    └── index.html      # Web version (single file, Canvas particle rendering)
```

### License

[MIT](LICENSE)
