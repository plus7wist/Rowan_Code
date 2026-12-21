# Changelog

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
