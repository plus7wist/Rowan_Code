# Rowan Code

基于 Noto Sans Mono CJK SC 修改的等宽字体，当前修改小写字母 i 和数字 0 的字形。

## 字体命名

- 字体族名: Rowan Code
- Regular 全名: Rowan Code Regular
- Regular PostScript 名: RowanCode-Regular
- Bold 全名: Rowan Code Bold
- Bold PostScript 名: RowanCode-Bold

## i 字形参数

坐标单位为 font unit，UPM 为 1000，advance width 保持 500。

### Regular

- 底部横脚: x 110 到 390，y 0 到 64
- 竖干: x 204 到 296，y 64 到 544
- 顶部短线: x 130 到 230，y 488 到 544，粗细 56
- 圆点: 保持原字形
- left side bearing: 110

### Bold

- 底部横脚: x 95 到 405，y 0 到 84
- 竖干: x 176 到 324，y 84 到 562
- 顶部短线: x 110 到 230，y 489 到 562，粗细 73
- 圆点: 保持原字形
- left side bearing: 95

## 0 字形参数

- Regular: 圆点中心 (250, 357)，半径 56
- Bold: 圆点中心 (250, 362)，半径 48
- advance width: 保持 500，外轮廓不变

## 目录结构

- original: 原始 Noto Sans Mono CJK SC 字体
- dist: 生成的 Rowan Code 字体
- scripts: 构建脚本
- examples: 设计过程中的示例图片

## 构建

需要 fontTools。执行：

```
PYTHONPATH=/home/plus7wist/.local/lib/python3.11/site-packages python3 scripts/build_fonts.py
```

输出文件：

```
dist/RowanCode-Regular.otf
dist/RowanCode-Bold.otf
```

## 许可

原始字体基于 SIL Open Font License 1.1，修改版保留原版权与许可信息。
