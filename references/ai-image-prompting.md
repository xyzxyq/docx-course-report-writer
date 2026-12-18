# 内置生图 · 从报告段落到学术插图

仅在用户明确启用、确认插入数量和矢量需求后加载。先按[图形选型](figures-and-diagrams.md#先判断画法)筛掉直接绘制更准确的图，再按需看[插图正反例](academic-figure-examples.md)。无需复制整份指南到每次生图请求。

## 先读文风与证据，再选图

1. 读取已确认的内容风格、图所在段落、前后论证和任务书。用一句话写清读者看完应能解释什么，标出证据支持的关系和不能推出的结论。正文还没写时用已核实的段落提纲。把术语和缩写对齐正文。
2. 正式学术报告通常用论文中的方法图、机制剖面或消融设计对照图。实验纪实优先表现条件、控制变量与记录位置。个人心得可减少术语，画实际经历过的决策或迭代，不能虚构过程。风格未确认先询问。学校样稿优先，借鉴分组、字级和线型，避免照搬他人的标识、结论或构图细节。
3. 每张图对应一个有视觉增益的问题。数量按需时不必用满。例如首图解释数据从哪里来，次图放大关键机制。先核对每个模块和连线。并列对照按相同基线对齐，层级用包含关系，时序用方向，反馈需有返回目标。无依据不画因果箭头。不发明组件、曲线、性能数字、实验照片或界面。
4. 按实际插图宽度约束文字。中文报告优先短中文标签，专业缩写沿用正文。统一全篇的角色配色、术语、字号和箭头语义。先减次要说明再放大关键关系，勿为凑密度加方框。实测图从数据绘制，截图取自真实界面。

## 每图只记一次

Use knowledge-structure-driven planning: information architecture first, visual style second. Choose one core question and a specific knowledge point. Inventory required knowledge modules, named modules, directional relationships, labels, arrows, legend, and layering. Each decorative element must have a semantic function.

把以下字段写入已有图像记录，可共用全篇风格和路径。附上实际发送的提示词，避免重复抄写。不要把内部记录、私有路径或无关内容发送给生图工具。

```text
- Section / writing style / reader question:
- Knowledge point explained: 支撑段落、已知事实、不能推出的内容
- Named modules: 图内用词、组成部分、必须可辨认的细节
- Directional relationships: 起点 → 操作 → 终点，无方向时注明分组或对照
- Label/arrow/legend/layer plan: Visible text plan、线型、分组及灰度阅读
- Semantic decoration rule: 每种图元表达什么，避免哪些错误
- Output: 插入宽度、宽高比、位图直插或矢量复现、验收要点
```

## 可直接填充的提示词

```text
为《〈课程名〉》的〈小节〉画一幅〈学术方法图／实验设计对照图／机制局部图〉。正文采用〈已确认的文风〉，读者需要看懂〈一个具体关系〉。依据〈确认的事实〉，只表现〈范围〉。
〈具体描述主对象及其局部结构〉。从〈入口〉沿〈路径〉到〈出口〉。〈A 与 B 如何对应、汇合或分开〉。〈不能连接的两处及原因〉。把〈关键差异〉放在视觉中心，用〈具体几何、剖面或匹配位置〉解释，其他信息退居次层。
图内用语沿用正文，〈逐个列出核心标签及其位置〉。〈线型和箭头〉表示〈含义〉，〈需要时给出小图例〉。图号、图题、长说明交给正文。
成图按〈宽〉毫米插入，比例〈宽高比〉。白底，深色字，短标签水平排，主次两级，统一笔画，线端清楚，四周留安全边。用少量低饱和色区分角色，并用轮廓、线型或位置保证灰度可读。〈加入本次输出路线的要求〉。
不画〈最容易误导读者的具体内容〉，无装饰底纹、悬浮阴影、宣传标题、水印或无来源数字。
```

Delete irrelevant clauses. Aim for a teaching information graphic, paper overview figure or system pipeline figure, not a technology poster. Generic tech aesthetic words are insufficient. Every visible element must map to a named concept. Do not use futuristic AI artwork. Do not add meaningless glowing lines. Do not add random servers. Do not add random cubes. Do not pile up abstract neural-network decoration.

### Training flow example for explicit image-generation trials only

For a normal report, draw these lanes and links directly in TikZ or native PPTX.

```text
Draw a two-lane methods figure for a formal machine learning report. Explain how training updates parameters while inference uses them unchanged. In the upper lane, connect Training Data → Preprocessing → Neural Network → Prediction. Label the model-to-prediction arrow “Forward Pass”. Feed Prediction and a separate ground-truth Label into Loss Function. Route Backpropagation from the loss to Optimizer / Update Weights, then return to the network parameters along the outer lower edge of the training lane.
In a separate lower lane show New Sample → Preprocessing → Frozen Model → Inference Output. Connect the trained parameters to the frozen model with a single thin arrow labelled “Copy once”. No ground truth, loss or update path in the inference lane. Use a white canvas, dark type and solid flow lines. Distinguish the dashed update loop with a compact key. Fit 150 mm width at 2:1. Keep all labels legible. No scores, invented charts or page title.
```

## 生成与复核

通过宿主可用的内置图像生成工具实际生成。保存原图、日期、提示词、图号、示意用途和审核结果。先按正文逐段走读图的主路径，再查支路、缺失、文字与缩小后的可读性。反馈要定位到具体对象、应改的关系和应保持的构图。保留有效部分，集中修正缺陷。重试不计作新增插图。

**需要矢量图**。生成前确认复现和导出能力。提示词要求分离的轮廓、平面填色、清晰端点、无纹理遮挡。生成后必须按[矢量复现流程](ppt-figure-reconstruction.md)逐图重建并核验。可以在原生重建时修正文字和局部错误。核心结构失真先修正参考图。禁止以“矢量风格”位图代替交付。

**位图直插**。要求一次成图含最终文字和符号。Architecture, schematic, flowchart, pipeline, and model-structure figures must have readable final text labels in the accepted one-pass text-to-image output. No post-generation label overlay. Final text labels are required.

Actor/Critic text review checks whether labels are readable, accurate, relevant, and non-garbled. The plan is not a strict whitelist. Keep reasonable extra text if it clarifies a relationship. Do not reject a figure only because it contains useful text outside the initial plan. Reject or regenerate when visible text is unreadable, misleading or unsupported.

在成品宽度检查错别字、符号、图例和箭头，确认图题只出现一次。失败时具体指出错误并重新生成。确实无法达到数量、质量或矢量要求时报告缺口，变更交付方式须获得用户同意。

## 可选参考

[CCFA-Skills 的 ccf-visual-composer](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-visual-composer/SKILL.md) 可供参考学术方法图的内容梳理、整体生成与针对性微调。它的生图流程以位图交付，不能承担矢量重建。仅借鉴与本次选择相符的绘图思路，无需安装、加载整套工作流或重复问答。若工具不可用，明确区分已完成的提示词与尚未生成的图。
