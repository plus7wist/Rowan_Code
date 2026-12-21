# Rowan Code

基于 Noto Sans Mono CJK SC 修改的等宽字体，当前修改小写字母 i、大写字母 I 和数字 0，并对 CJK 汉字统一做圆角处理。

## 字体命名

- 字体族名: Rowan Code
- Regular 全名: Rowan Code Regular
- Regular PostScript 名: RowanCode-Regular
- Bold 全名: Rowan Code Bold
- Bold PostScript 名: RowanCode-Bold

## i 字形参数

坐标单位为 font unit，UPM 为 1000，advance width 保持 500。

### Regular

- 竖干: x 190 到 282，y 0 到 544
- 顶部: 平直，无起笔曲线
- 底部弧形弯钩: 向右延伸到 x 382，底部 y 0
- 圆点: 中心 x 236，保持原半径 64
- left side bearing: 172

### Bold

- 竖干: x 160 到 308，y 0 到 562
- 顶部: 平直，无起笔曲线
- 底部弧形弯钩: 向右延伸到 x 418，底部 y 0
- 圆点: 中心 x 234，保持原半径 88
- left side bearing: 146

## I 字形参数

### Regular

- 竖干: x 203 到 297
- 下横: x 70 到 430，y 0 到 77
- 上横: x 100 到 400，y 655 到 735
- 上横以竖干中心 250 对称，左右各伸出 103

### Bold

- 竖干: x 174 到 323
- 下横: x 51 到 449，y 0 到 122
- 上横: x 89 到 408，y 619 到 743
- 上横以竖干中心 248.5 对称，左右各伸出 85

## 0 字形参数

- Regular: 圆点中心 (250, 357)，半径 56
- Bold: 圆点中心 (250, 362)，半径 48
- advance width: 保持 500，外轮廓不变

## 中文字形圆角

- 对 CJK 统一表意文字及扩展区的轮廓统一做圆角处理
- Regular 圆角半径 24，Bold 圆角半径 32
- 转角阈值 15°，同时处理直线和三次贝塞尔曲线的转角
- 圆角后的中文字形缓存在 cache/ 目录

## 目录结构

- original: 原始 Noto Sans Mono CJK SC 字体
- dist: 生成的 Rowan Code 字体
- cache: 中文字形圆角缓存
- scripts: 构建和打包脚本
- examples: 设计过程中的示例图片
- release: 打包输出目录
- CHANGELOG.md: 版本日志
- VERSION: 当前版本号
- LICENSE.txt: 字体许可

## 构建

在项目根目录创建并使用虚拟环境：

```
python3 -m venv venv
./venv/bin/pip install fonttools pillow
```

构建分两步。

第一步，生成中文字形圆角缓存。只有在修改中文字形、圆角参数或更新原始字体时才需要，耗时约数分钟：

```
./venv/bin/python scripts/build_fonts.py --cjk-only
```

第二步，从缓存构建最终字体。之后只调整西文字形时只需运行这一步，耗时几秒：

```
./venv/bin/python scripts/build_fonts.py
```

缓存按字重和圆角半径保存在 cache/ 目录。缓存不存在或比原始字体旧时，默认构建会自动先执行第一步；需要强制重建缓存时使用：

```
./venv/bin/python scripts/build_fonts.py --rebuild-cjk
```

输出文件：

```
dist/RowanCode-Regular.otf
dist/RowanCode-Bold.otf
```

## 打包

执行：

```
./venv/bin/python scripts/package.py
```

脚本会先运行构建（优先使用 cache/ 中的中文字形缓存），再把字体、README、CHANGELOG、LICENSE 和预览图打包到 release/RowanCode-v1.2.0.zip。

## 文本渲染

用最新构建的 Rowan Code 将文本文件渲染为图片：

```
./venv/bin/python scripts/render_text.py input.txt output.png
```

可选参数：

- --font: 指定字体文件，默认使用 dist/RowanCode-Regular.otf
- --size: 字号，默认 32
- --padding: 边距，默认 24
- --line-spacing: 行高倍数，默认 1.4
- --background: 背景色，默认 white
- --color: 文字颜色，默认 black

## 许可

原始字体基于 SIL Open Font License 1.1，修改版保留原版权与许可信息。
