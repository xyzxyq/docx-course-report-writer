# 同一篇报告，两种插图

[《智能系统分析与设计》示例报告](report.pdf)用圆盘机器人穿越货架的几何算例说明如何选择画法。封面为示例信息，报告中的数值由给定几何条件计算，不代表实车测量。

| 读者需要看清什么 | 选择和核验 |
|---|---|
| 第 3 页，图 1.1 的部件如何装在同一底盘上 | 根据[实际提示词](prompt.txt)生成[概念原稿](reference.png)，按遮挡顺序重建[可编辑 PPTX](robot.pptx)。从幻灯片导出[矢量 PDF](latex/figures/robot.pdf)并插入。没有实物图纸，不能从这张图推断尺寸、接线或设备型号。 |
| 第 4 页，代码 2.1 如何处理投影越界 | 直接排入算例执行的[函数源文件](latex/projection.py)。对照第 8、9 行处理零长度的分支，第 11 行限制投影参数。 |
| 第 5 页，图 3.1 的中心路径是否安全 | 直接[用 TikZ 按坐标绘图](latex/figures/routes.tex)。模型生成的圆滑包络容易抹去两处相交圆弧的细小凹口。控制点与运动范围有数学含义，直接画更容易复核。 |

| 生成原稿 | PPTX 实际导出 |
|---|---|
| [![概念原稿](reference.png)](reference.png) | [![矢量复现](../../docs/previews/robot.png)](latex/figures/robot.pdf) |

4 个外置标注各自指向一个部件，电池和控制板以颜色、位置和轮廓区分。保留轮组遮挡和雷达高度，简化金属反光、接插件、接线与局部轮廓。复现使用 13 组原生对象，含 515 个形状和 4 段可编辑文字。引线由原生路径构成，移动部件后需要检查引线落点。复核时在副本修改了雷达标注和窗口颜色，并用 LibreOffice 再次导出。尚未验证 PowerPoint 和 WPS 的字体替换。

## 从源码复建

在本目录运行。算例只需 Python 标准库。编译需带有 ctex、Fandol、TikZ、fvextra、needspace 和 tcolorbox 的 XeLaTeX 环境。保留现成的图和结果文件也可直接编译。

```sh
python latex/experiment.py
python ../../scripts/qa_vector_figure.py robot.pptx latex/figures/robot.pdf
cd latex
latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex
```

第二条命令需 PyMuPDF。它只检查对象与矢量结构。修改幻灯片后，重新导出为 `latex/figures/robot.pdf`，检查图 1.1 在报告中的文字、遮挡与图题。修改场景参数后同步更新 [TikZ 图](latex/figures/routes.tex)、[算例断言](latex/experiment.py)和[正文解释](latex/main.tex)。

[原始结果表](latex/results.csv)覆盖两条路径和四个半径。两排货架之间为 0.60 m，半径 0.30 m 时接触即判碰撞。半径 0.50 m 时绕行净间隙约 0.533 m。只比较这两条路径，不证明绕行最优。

## 从结果表独立核对图和正文

[可编辑 SVG](clearance.svg) · [矢量 PDF](clearance.pdf) · [绘图程序](clearance.py) · [核对记录](checks.json)

![两条路径在四个半径下的配对净间隙](../../docs/previews/clearance.png)

这张补充图与报告表 3.1 使用同一份 CSV。四行分别比较两条路径，黑线表示零间隙。连线表示同一半径下两条路径的差距。输入为确定性几何算例，没有重复试验或统计误差棒。图内保留三位小数，通行判定使用程序中的未舍入值与容差。

在仓库根目录运行以下命令。输出新 SVG 后用浏览器打印为 PDF，纸张设为 456 × 201 pt，边距为零，保持原比例和背景颜色。检查字体嵌入和导出图中的数据点。已有 PDF 使用 Chrome 导出。

```sh
python examples/robot-path-report/clearance.py > clearance-check.svg
python scripts/qa_report.py examples/robot-path-report/checks.json examples/robot-path-report/report.pdf
python -m unittest discover -s tests -p test_clearance_figure.py -v
```
