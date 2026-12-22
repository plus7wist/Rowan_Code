# Changelog

## 1.3.0 - 2026-12-22

### Added
- 新增 scripts/render_modified_chars.py，渲染所有宽度被规范化的字符并分页输出

### Changed
- 将 cmap 映射字形的非零 advance width 统一规范为 500 和 1000，组合用字符保持 0
- 超出目标格子的字形做水平缩放并居中，同时更新 hmtx 和 CFF charstring 宽度
- 字体被 fontconfig 识别为 dual-width，Pango 和 GNOME Console 将其视为等宽字体

### Fixed
- 修复 GNOME Console 字体选择器不显示 Rowan Code 的问题

## 1.2.0 - 2026-12-21

### Added
- 对 CJK 汉字轮廓统一做圆角处理，Regular 半径 24，Bold 半径 32
- 新增 scripts/cjk_rounding.py，支持直线和三次贝塞尔曲线的圆角处理与预览
- 新增中文字形圆角缓存，将构建拆分为中文缓存和最终构建两步

### Changed
- 调整西文字形时直接复用 cache/ 中的中文字形缓存，构建时间从约 6 分钟降到约 5 秒
- 更新 README 中的构建和圆角参数说明

## 1.1.0 - 2026-12-21

### Added
- 新增打包脚本和版本日志
- 新增文本渲染脚本 scripts/render_text.py

### Changed
- i 字形改为直竖干，去掉顶部起笔曲线
- 加大 i 底部弯钩，竖干和圆点左移
- i 底部弯钩上移到基线 y 0，缩短竖线整体高度
- 大写 I 上横对称缩短，Regular 为 x 100 到 400，Bold 为 x 89 到 408
- 保存字体时跳过 CFF 全局 FontBBox 重算，显著加快构建速度

### Fixed
- 修复 i 字形曲线过多、视觉过于突出的问题

## 1.0.0 - 2026-12-20

### Added
- 基于 Noto Sans Mono CJK SC 生成 Rowan Code Regular 和 Bold
- 修改 i 字形，增加底部弯钩和顶部弧形起笔
- 修改 0 字形，在内部增加圆点以区分字母 O
