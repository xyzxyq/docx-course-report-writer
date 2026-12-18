# 预约示例的图像记录

图1.1 由本例 `booking.py` 前三组独立输入绘制，采用统一的半小时时间刻度。原始设计为 `assets/intervals-reference.tex`，按其渲染重建的可编辑源文件为 `assets/intervals.pptx`，报告使用从幻灯片导出的 `assets/intervals.pdf`。已有预约为 [600, 660)，三组申请分别重叠 0、30、0 分钟。图中斜线表示交集。数据用于说明判定规则，不代表真实学校的预约记录。

使用 XeLaTeX 编译初稿，使用 LibreOffice 导出 PPTX。正文与测试数据同步修改，核对时间轴上所有端点、图题与文中解读。未使用内置生图。
