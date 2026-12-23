# Rowan Code

![Rowan Code 改动预览](rowan-code-preview.png)

基于 Noto Sans Mono CJK SC 修改的等宽字体，提供 Regular 和 Bold 两个字重。

## 字体命名

- 字体族名: Rowan Code
- Regular 全名: Rowan Code Regular
- Regular PostScript 名: RowanCode-Regular
- Bold 全名: Rowan Code Bold
- Bold PostScript 名: RowanCode-Bold

## 主要修改

- 小写 i: 直竖干，加大底部弯钩
- 大写 I: 上横对称缩短
- 数字 0: 内部增加圆点
- CJK 汉字: 统一做圆角处理，Regular 半径 24，Bold 半径 32
- 字符宽度: cmap 映射的非零 advance 统一为 500 或 1000，常见 A 类和 N 类符号按默认终端宽度改为半宽 500，修复引号、箭头、数学符号、制表符和块元素等错位
- 元数据: 标记为等宽字体，兼容 fontconfig、Pango 和 GNOME Console

## 对比图

对比图从 original/ 的原字体和 dist/ 的 Rowan Code 绘制，不提交到 git，发布包会附带。README 顶部的改动预览图提交到 git。

[i 字形](examples/i_before_after.png)

[I 字形](examples/I_before_after.png)

[0 字形](examples/zero_before_after.png)

[中文字形圆角](examples/cjk_rounding_before_after.png)

[字符宽度规范化](examples/width_fix_before_after.png)

重新生成对比图：

```
./venv/bin/python scripts/render_feature_comparisons.py
```

重新生成 README 预览图：

```
./venv/bin/python scripts/render_readme_preview.py
```

## 构建

创建虚拟环境并安装依赖：

```
python3 -m venv venv
./venv/bin/pip install fonttools pillow
```

生成字体：

```
./venv/bin/python scripts/build_fonts.py
```

首次构建或修改中文字形、圆角参数时会自动生成 cache/ 中的圆角缓存。强制重建缓存可加 --rebuild-cjk，只重建缓存可使用 --cjk-only。

输出文件：

```
dist/RowanCode-Regular.otf
dist/RowanCode-Bold.otf
```

## 打包

```
./venv/bin/python scripts/package.py
```

打包结果输出到 release/ 目录，包含字体、文档、预览图和特性对比图。

## 文本渲染

```
./venv/bin/python scripts/render_text.py input.txt output.png
```

使用 --help 查看可选参数。

## 许可

本字体基于 Noto Sans Mono CJK SC 修改，原版权归 Adobe 所有。Rowan Code 修改版同样以 SIL Open Font License 1.1 发布。完整许可和版权声明见 LICENSE.txt。
