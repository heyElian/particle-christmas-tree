# 3D 粒子圣诞树 · 电影级转场

一棵由数千颗粒子组成的 3D 圣诞树，四幕场景之间以电影级粒子形变转场，自动轮播。带举牌祝福，可以写上对方的名字，生成专属分享链接发给 TA。

**在线演示：https://iosyy.cn**（演示站节后可能关闭，源码在这里，随时可以自己跑）

![盛典烟花金树](docs/screenshots/finale.jpg)

## 四幕场景

1. **翡翠金星圣诞树** — Emerald & Gold Convergence
2. **赛博极光全息树** — Cyber Aurora Hologram
3. **螺旋星系解构** — Galaxy Vortex
4. **盛典烟花金树** — Grand Finale Blossom Tree

场景之间不是生硬切换，粒子会散开、流动、再聚合成下一棵树。默认自动轮播，也可以手动跳幕。

![翡翠金星圣诞树](docs/screenshots/emerald.jpg)

## 举牌祝福

树旁有一块小举牌，轮播祝福语。点举牌（或按 `T`）可以自定义：

- 填对方称呼，自动生成「XX 圣诞快乐 / XX 天天开心 / XX 平安顺遂」三连轮播
- 或者完全自定义多条文案，逗号分隔
- 一键复制专属分享链接，对方打开就是写给 TA 的祝福

![自定义举牌祝福](docs/screenshots/blessing.jpg)

## 玩法

- **旋转 / 缩放**：鼠标拖动或单指滑动旋转，滚轮或双指捏合缩放
- **放烟花**：点击空白处，或按 `F`
- **下一幕**：按 `N` / `→`，或点「下一幕转场」
- **雪花 / 粒子密度**：底部按钮循环切换档位
- **录制 5s**：网页版可录制 5 秒纯净动画视频，下载分享
- **隐藏界面**：按 `H`，只留树本身，适合截图录屏
- **重置视角**：按 `R`
- **中英切换**：右上角 `EN` 按钮

## 运行

### 网页版（零依赖）

`static/index.html` 是单文件自包含页面，不依赖任何 CDN。直接用浏览器打开就能看，或者起个本地服务：

```bash
python3 web_server.py --open
# 默认 http://127.0.0.1:8080，可用 --host / --port 修改
```

`web_server.py` 只用 Python 标准库，不需要装任何东西，附带 `/health` 健康检查接口，部署到服务器也方便。

### 桌面版（pygame）

```bash
pip install pygame-ce numpy
python3 christmas_tree.py --name 小美
# 或自定义举牌文案：
python3 christmas_tree.py --text "圣诞快乐,天天开心,平安顺遂"
```

## 项目结构

```
├── christmas_tree.py   # 桌面版（pygame-ce + numpy，2600 颗树粒子 + 雪花）
├── web_server.py       # 零依赖静态服务器（Python 标准库）
└── static/
    └── index.html      # 网页版（单文件，Canvas 粒子渲染）
```

## License

[MIT](LICENSE)
