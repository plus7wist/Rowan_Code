# Changelog

## Unreleased

### Changed

- 移除 scripts/render_feature_comparisons.py 和发布包中的逐特性对比图，统一使用 README 预览图
- 删除单独的 RELEASE_README.md，发布包直接使用根目录 README.md
- 合并渲染脚本为 scripts/render_text.py，支持 @font、@font-compare、@bold、@regular 命令，预览图文本改由 scripts/preview.txt 提供

## 1.6.0 - 2026-12-31

### Changed

- 在原字形基础上为小写 j 和 l 增加顶部左侧短横线，其余轮廓保持原样
- 下移星号 * 使其垂直中心与加号 + 对齐，符合常见编程字体的做法
- 缩小加号 + 的外伸部分并保持笔画粗细不变，使整体大小更接近常见编程字体
- 调整 -、=、<、>、~ 运算符：减号与加号的横杠对齐，等号收窄并缩小间距，尖括号和波浪号调整宽高比例
- 重做 README 预览图为展示新字形的完整 C 代码场景

### Fixed

- 将 OS/2.xAvgCharWidth 设为半宽 500，修复 Windows GDI 字体预览把西文字形显示为全宽的问题
- 移除原字体继承的 DSIG 数字签名，避免修改字形后仍显示为已数字签名

## 1.5.0 - 2026-12-28

### Changed
- 小写 i 顶部左侧增加短横线，Regular 延伸到 x=110，Bold 延伸到 x=92
- 小写 i 的竖干和圆点改为居中于字框中心 x=250，底部弯钩同步右移

## 1.4.1 - 2026-12-23

### Fixed
- 修正 LICENSE.txt 中重复的 OFL 声明
- 补充 README 许可说明，明确修改版同样以 SIL Open Font License 1.1 发布
- 统一字体元数据中的版本号为 VERSION 文件中的版本，涵盖 nameID 3、nameID 5、head.fontRevision 和 CIDFontVersion

## 1.4.0 - 2026-12-23

### Added
- 新增 scripts/render_feature_comparisons.py，绘制 i、I、0、中文字形圆角和字符宽度的修复前后对比图
- 发布包附带 examples/ 下的特性对比图，README 增加对比图链接

### Changed
- 将常见 A 类和 N 类符号中 advance 为 1000 的字符改为 500，范围包括标点、箭头、数学运算符、杂项技术符号、制表符、块元素、几何图形和杂项符号
- Box Drawing 和 Block Elements 按 500 格缩放，保持相邻字符无缝拼接
- 跳过与 W 类和 F 类共用 glyph 的码位，避免破坏全宽字符
- 精简 README，脚本注释和 docstring 改为中文

### Fixed
- 修复终端中弯引号等符号因 advance 与 wcwidth 不一致导致的重叠和错位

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
