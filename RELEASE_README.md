# Rowan Code

![Rowan Code 改动预览](preview.png)

基于 Noto Sans Mono CJK SC 修改的等宽字体，提供 Regular 和 Bold 两个字重。

## 字体命名

- 字体族名: Rowan Code
- Regular 全名: Rowan Code Regular
- Regular PostScript 名: RowanCode-Regular
- Bold 全名: Rowan Code Bold
- Bold PostScript 名: RowanCode-Bold

## 主要修改

- 小写 i: 直竖干，左上短横线，加大底部弯钩
- 小写 j 和 l: 在原字形基础上增加顶部左侧短横线，其余轮廓保持不变
- 大写 I: 上横对称缩短
- 数字 0: 内部增加圆点
- 星号 *: 垂直中心与加号 + 对齐，和常见编程字体一致
- 加号 +: 缩小整体尺寸但保持笔画粗细，和常见编程字体比例接近
- 运算符: 减号、等号、尖括号和波浪号按编程字体比例调整，减号与加号横杠对齐
- CJK 汉字: 统一做圆角处理，Regular 半径 24，Bold 半径 32
- 字符宽度: cmap 映射的非零 advance 统一为 500 或 1000，常见 A 类和 N 类符号按默认终端宽度改为半宽 500，修复引号、箭头、数学符号、制表符和块元素等错位
- 元数据: 标记为等宽字体，兼容 fontconfig、Pango、DirectWrite 和 Windows GDI；移除失效的数字签名

## 对比图

### i 字形

![i 字形](examples/i_before_after.png)

### I 字形

![I 字形](examples/I_before_after.png)

### 0 字形

![0 字形](examples/zero_before_after.png)

### 中文字形圆角

![中文字形圆角](examples/cjk_rounding_before_after.png)

### 字符宽度规范化

![字符宽度规范化](examples/width_fix_before_after.png)

## 许可

本字体基于 Noto Sans Mono CJK SC 修改，原版权归 Adobe 所有。Rowan Code 修改版同样以 SIL Open Font License 1.1 发布。完整许可和版权声明见 LICENSE.txt。
