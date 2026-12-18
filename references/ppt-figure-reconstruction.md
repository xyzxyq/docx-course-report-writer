# 内置生成 → 高保真矢量复现 → 报告

仅用于已选定内置生图且要求矢量版的插图。直接绘制的图保留原生文件，跳过生图与复现。默认交付可编辑 PPTX 和单图矢量 PDF。若已指定其他格式，如原生 SVG，直接按该格式重建，检查独立文字、路径和分组，跳过 PPT 专属操作。保留可编辑源文件和对应插图。未请求矢量版的位图无需此流程。

## 高保真复现

1. **固定参照**。保留审核通过的原图。记录宽高比、留白、对象层级、对齐关系、图例与颜色语义。以相同宽高比创建画布，按相对坐标设置主要轮廓、分栏与锚点。先还原整体布局，再补局部细节。
2. **逐层重建**。形状、曲线、文本、符号和连接线独立可编辑，按语义分组命名。复现原图的字级、行距、填色、边界、箭头和转折。禁止整页贴图、切片拼图、隐藏原图或把位图封进 SVG/PDF。文字与事实以核实过的段落为准，记录必要纠错。已确认要纯矢量时，残留位图需修复或与用户解决，不能降级后报通过。
3. **同尺寸对照**。将原图和重建源文件的真实渲染按相同宽度并排检查，必要时叠合定位偏差。逐项比对对象数量和相对位置、起终点及方向、图层遮挡、配色、文字和留白。再以最终插入宽度检查导出图和正文。发现偏差则修复源文件并重新导出、插入和检查。禁止只凭文件后缀、对象数量或相似度分数宣称高保真。
4. **交付留痕**。每张图保留原图、源文件、矢量导出和对应报告页码，记录有意修正与未验证项。无需把过程写进正文。

## 复杂结构的可编辑性

[机器人样例](../examples/robot-path-report/README.md)使用带曲线的原生自由形状。按遮挡次序分为后壁、轮组、电池、控制板、雷达和前缘等部件。把引线、端点与文字按标注分组，避免移动一个部件需要逐个选择数十条路径。密集针脚可简化，关键轮廓、遮挡和标注指向要保留。需要有名称的部件组和闭合曲面时，优先选能直接写出这些对象的工具。

快速预览可能漏画箭头或虚线。用目标办公软件实际导出，原图、导出图与成品页按同宽对照。另存副本，改一个标签和一个部件填色，重新导出确认变化，排除背景图覆盖或字体不显字。说明用哪种软件验证及与原稿的差异。

## Preflight

Use the installed skill catalog to select an available reconstruction skill, such as `nature-image2ppt`, and read its instructions only now. Check the actual runtime/tool availability; a skill name in the catalog does not prove its dependencies work. Follow the selected skill's own artifact/QA contracts without inventing a second implementation or state ledger. If unavailable, use a suitable existing native-slide authoring tool when it can meet the same requirement; otherwise report the missing capability. Do not silently substitute an image-only PPT for editable reconstruction.

Confirm the chosen report format and target application, available PPT authoring/export tools and vector insertion route before committing to the figure workflow. No automatic skill/software installation. For complex photos, textures or artwork, identify parts that would remain raster; if that conflicts with the requested full-vector outcome, resolve it before production.

## PPTX 导出

可对照[中文时间轴样例](../examples/sample-report/README.md)检查编辑与导出。移除主题继承的阴影、发光或其他会栅格化的效果，必要时检查导出 PDF 中是否仍有位图。

每张图使用一张紧凑幻灯片，单独导出对应 PDF。用 `python scripts/qa_vector_figure.py figure.pptx figure.pdf` 初筛原生图元、可编辑文字、画布比例和可见位图。多页 PPTX 用 `--slide N` 选页。选定路线无法保证矢量时，先尝试修复导出方式。若将改变交付物，说明影响并征求用户决定。

## Word insertion boundary

The requested route is editable PPT → exported PDF → Word figure. Do not promise that inserting a PDF object in Word makes the illustration native editable Word shapes or preserves all vector content: the stored object, displayed preview and exported report PDF can differ. Verify the actual target version of Word/WPS on Windows/macOS.

When direct PDF insertion cannot preserve the intended appearance/vector content, retain the PDF as the master export and derive a vector SVG from it (or export SVG from the same PPT source), then insert that SVG using a supported Office application/tool. Microsoft documents [SVG insertion/editing in Microsoft 365, including Mac](https://support.microsoft.com/en-us/office/graphics-visuals/edit-svg-images-in-microsoft-365); it also notes that [PDF conversion can lose document structure](https://support.microsoft.com/en-us/word/opening-pdfs-in-word). These do not establish WPS support or the behavior of a particular installed version.

`build_report.py` now accepts PDF/SVG in the existing Markdown figure syntax. It delegates these two formats to `scripts/vector_figure.py`; ordinary raster insertion is unchanged. The optional dependency is **PyMuPDF**, installed into the same Python environment that runs the builder. `check_environment.py` reports whether that dependency can be found; it does not prove rendering fidelity.

```sh
python -m pip install PyMuPDF
python scripts/build_report.py --draft report-draft.md --refs references.md --root . --output output/report.docx --title "Report title"
```

Use either input in the draft, with the usual caption and width rules:

```markdown
![Transformer architecture](figures/transformer.pdf)
图片宽度：15cm

![Transformer architecture](figures/transformer.svg)
图片宽度：15cm
```

The PDF must be an unencrypted **single-page** figure; export the desired slide separately. PDF paths remain paths and text becomes SVG glyph outlines to avoid receiving-machine font substitution. An SVG input is retained as supplied. Inputs must be self-contained static SVG: scripts, event handlers, DTDs, external file/network references, CSS imports and animated content are rejected. Use outlined text for portable SVG fonts. Embedded raster subparts remain raster; the converter does not trace them or certify vector purity. Complex SVG effects still need visual comparison.

The DOCX contains a normal PNG preview plus a separate `image/svg+xml` part referenced by Office's `asvg:svgBlip` extension. This is a vector picture, not an attached PDF object and not native editable Word shapes. Older or incompatible clients may use the PNG preview. A PNG in `word/media/` is therefore expected; its presence alone does not prove a rasterized report. Inspect the SVG relationship and, crucially, the **actual report export**. Rebuild from the original PDF/SVG path so later report builds retain the figure automatically.

## Verify the complete route

1. Inspect PPTX slide XML: text in `p:sp`, arrows in `p:cxnSp`, and no full-slide picture standing in for those objects. Modify a text run or shape in a disposable copy, save, reopen and render it. Preserve the unmodified source. Application selection/editing is an additional check when available.
2. Export the PPT to a fresh PDF location. Inspect the rendered page and PDF paths/text versus images. Remove unwanted shadows/glows if they create raster effects. With PyMuPDF, `page.get_drawings()`, `page.get_text()` and `page.get_image_info()` provide evidence about drawn content; counts alone do not prove semantic correctness.
3. Build the DOCX from that PDF, export the DOCX using the target application, and check its pages. For a pure-vector figure, visible content in the figure region must include paths/text and no raster image instances. For mixed figures, record precisely which subparts remain raster. Keep a render to verify labels/arrows were not lost or clipped.
4. Record the application/version, source hashes and result. LibreOffice proves its own export behavior; it does not prove Microsoft Word or WPS behavior. Deliver the PPTX, figure PDF, any SVG derivative, DOCX and checked report PDF together. See [the recorded Transformer run](../docs/verification-2026-10-23.md#transformer-vector-figure-end-to-end-run) for the actual tested scope.

If a chosen companion reconstruction tool cannot express required connector geometry, use an available native-slide library within the user's authorized scope and record that fallback. Do not report the companion tool's QA gates as passed. Preserve one reproducible source for the chosen route; do not patch only the final deck.

For LaTeX, use the verified PDF figure in the native project. For Typst, use a supported vector input such as SVG and verify the installed compiler's behavior; do not assume direct PDF-image support. Preserve the same PPTX/PDF source deliverables.

## Acceptance and delivery

- **Editable source:** diagram text/shapes/connectors can be selected and edited in PPT; an entire screenshot on a slide fails this criterion. Inspect the package/object structure and, when available, the target desktop application.
- **Vector preservation:** inspect the exported figure PDF and final report PDF for paths/text versus rasterized regions. A PDF/SVG wrapper around a bitmap is not vectorization. State any mixed vector/raster result precisely.
- **Appearance/content:** compare the reconstructed slide, figure PDF and inserted report figure for correct labels/arrows, Chinese fonts, clipping, cropping and insertion-size readability. Library/LibreOffice checks alone do not establish WPS/PowerPoint appearance.
- **Deliverables:** report, editable PPTX, exported figure PDF, insertion SVG if used, and source/provenance. Explain that editability is provided by the PPTX; do not imply object-level editing inside Word was verified unless it was.
