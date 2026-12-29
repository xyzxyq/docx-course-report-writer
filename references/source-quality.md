# Source Quality

<a id="project-evidence"></a>

## 项目材料与参考文献分开

先判断来源的用途，尤其是“根据当前仓库写项目报告”这类任务。**读取过的文件清单绝不能直接转成文献表。** 执行以下分流。

| 材料 | 报告中怎样使用 | 核验记录 |
|---|---|---|
| 本项目源码、README、设计笔记、配置、接口定义、提交记录 | 正文解释实现、条件和限制，不给内部文件编号或加上标 | 记录相对路径、符号、必要行号和版本 |
| 日志、测试用例、截图、模型输出、数据文件 | 用已核实的结果、表格或图支撑陈述。仅有代码不能声称已运行 | 记录运行条件、原始证据位置与复算方式 |
| 任务书、评分细则、模板、工具记录、会话 | 据此组织和检查报告，不放进文献表 | 记录要求、来源与满足情况 |
| 真正引用的论文、标准、书籍、独立公开技术文档、正式发布的软件或数据集 | 核对原始出版信息与相应段落，正文标引，文末著录 | 记入文献台账 |

**写法示例**　假设实现和测试分别确认了过期令牌检查与一次拒绝请求。

- 删除“参考本项目 `src/auth.py` 文件[1]”和“[1] 项目组. README.md[EB/OL]”。把它们改名为“内部技术资料”、附仓库链接或移到“参考资料”仍不合格。
- 正文可写“服务在处理请求前检查令牌有效期。本次测试中，已过期的令牌被拒绝。”若只有实现，删去第二句。
- 仅工作记录保留 `src/auth.py → validate_token`、测试用例、结果与版本。需要提交代码清单时按题目另附，默认不生成“文件来源”附录。
- 若 README 指向外部标准，阅读并引用标准本身，区分标准要求与本项目行为。项目里存放的论文 PDF 也应引用原始出版物。外部项目的正式软件发布按公开版本与持久标识核验，不能一概拒绝 GitHub 或将本项目文件包装成公开文献。

**无外部引文时**，默认不生成文献表、空标题、独立分页、目录条目或“无”字样。DOCX 不写 `{{REFERENCES}}`，`--refs` 可省略。LaTeX / Typst 移除样例引文、示例条目和文献区块，清除相关目录与分页命令。若任务明确要求引用，针对具体论点查找并核实相关原始来源，无法满足时说明缺口。禁止为填满章节引入无关文献。

**修订旧稿时**，逐条查明来源。删除错误的本地条目时同步修订对应正文，保留真实外部引文，重排编号并复核交叉引用。检查最终文末与目录。`python scripts/qa_references.py <报告.docx或.pdf>` 辅助定位常见文件痕迹。扫描无法识别所有来源身份，仍须人工逐条核对。

默认数字顺序制下，DOCX 构建与文末检查均核对双向编号，包括合并引文、范围、重复条目、缺失和未引用条目。不要将代码下标、数学区间或目录页码当成文献。PDF 提取可能拆行、混入代码或丢掉上标，对可疑项回查源码和实际页面。作者年份制和复杂文献域要用原生工具核对。检查通过仅说明可识别的编号匹配，逐条查证原文仍是必需步骤。

## References

Prefer this order:

1. Original publications and official standards directly supporting a claim
2. Foundational references for stable facts
3. Recent authoritative papers for updated interpretation
4. Publicly accessible figure sources with traceable provenance

## Reference Metadata Lock

Verify each source in the `Reference Metadata Ledger` before drafting claims that cite it. Reuse verified metadata; update only changed or missing entries. Uncited sections do not need to wait for unrelated reference checks. GB/T 7714-2015 is the default citation standard for course reports unless the assignment or user template explicitly requires another standard.

For each cited source, record:

- citation number and short key
- source role: foundational source / recent literature / dataset / webpage / standard
- GB/T 7714-2015 source category and reference type marker, such as `[J]`, `[M]`, `[C]`, `[D]`, `[R]`, `[S]`, `[P]`, `[EB/OL]`, or another applicable marker
- authors or responsible organization exactly as verified
- title exactly as verified
- venue/source, publisher or official host
- year/date, volume, issue, pages, and update/access date when applicable
- DOI, or if no DOI exists, canonical URL, arXiv/PMLR/official paper page, publisher page, library record, standard record, or institutional metadata page
- metadata verification source and verification date
- intended in-text citation number and sections where it will be used

Verification rules:

- Do not invent authors, titles, venues, years, pages, issue numbers, DOI values, URLs, publishers, or access dates.
- Verify DOI values through the DOI resolver, Crossref, publisher page, official paper page, or another authoritative metadata source before writing the reference list.
- If a DOI is absent or cannot be resolved, record the authoritative substitute source used for the metadata. A missing DOI is acceptable only when the ledger explains why the reference is still valid.
- If a title or author list cannot be verified, do not cite the source. Replace it with a verifiable source or ask the user.
- Treat "paper exists" and "reference metadata is correct" as separate checks.

Identity and version checks when merging or updating references:

- Detect duplicates by normalized DOI or another verified identifier plus bibliographic identity, not citation-key spelling or a similar title alone. Consolidate confirmed duplicates and update citation keys/numbers in the source and rendered reference list together.
- Distinguish preprint versions, accepted manuscripts, final publications and corrections. Prefer the appropriate verified publication for the claim; do not silently swap versions or count them as independent evidence. If changing the cited version, reread the supporting passage/table and retain the actual version in the ledger.
- For online-first articles, use verified article numbers and publication state; absent volume, pages or DOI are not values to invent. Record unavailable/not-applicable fields in the ledger. Reuse an available citation-management tool for metadata work, but its output does not prove claim support.

Drafting and QA rules:

- Use sequential numeric GB/T 7714-2015 style by default.
- In-text citations must be superscript bracketed numeric citations like `[1]`, `[2-3]`, or `[1,3]`.
- The final reference list must be ordered by first citation appearance.
- The final reference list must use GB/T 7714-2015 punctuation, item order, reference type marker, DOI/URL placement, and template-consistent reference typography.
- Citation padding is a defect: cite only sources that support a specific sentence, claim, figure, method, or interpretation.

## Claim support and calculations

Metadata verification and claim support are separate. For central numerical, comparative, causal or conclusion-bearing statements, extend the existing evidence/run record with:

| Claim / section | Source locator | Evidence and conditions | Status / limitation |
|---|---|---|---|
| Precise statement to support | DOI/URL + page, table or section; or raw file + row/field | Observed / computed / literature-reported / interpretation; sample, units and setting | Verified / contradicted / unverified; permitted wording |

Use passage-level reading for these claims. An abstract, title, search snippet or a real DOI alone does not establish support. Check whether a reported result is experimental, simulated or predicted and whether the report's population, baseline and conditions match. Do not generalize a narrow result into an unconditional claim.

For derived percentages, improvements, averages and totals, retain the source values and calculation in the same record. Check units, denominator, sample size, uncertainty when reported, and percent versus percentage points. Prefer a small deterministic calculation over asking another model to agree. Do not rerun expensive experiments to reformat their saved results.

When sources disagree, record the differing conditions and preserve the uncertainty; do not resolve it by majority vote among agents. Unsupported essential claims stay unverified or block the relevant section. Optional unsupported claims can be removed. An unavailable full text limits what can be asserted; it is not permission to invent detail.

Reuse verified source and claim entries across workers. Reopen a source only for a changed claim, a missing locator, a substantive conflict or a time-sensitive update. This is a compact record of important claims, not a transcript of every sentence or search result.

## Recent Literature

- Use recent papers when they support a specific claim, section, or interpretation.
- Prefer reviews or major journal papers when the report needs synthesis.
- Avoid citation padding.

## Figures

For each figure, capture:

- file name
- figure role
- intended caption
- source page title
- source URL
- direct asset URL if available
- attribution or license note
- reason for inclusion

Also capture source type:

- experiment output
- self-drawn
- paper crop
- screenshot
- AI-generated

## AI-Generated Figures

For an AI illustration, keep one [prompt card](ai-image-prompting.md) alongside the actual prompt, tool/date, original, outcome and any reconstruction or correction notes. Reuse the existing figure ledger.

Never mark an AI-generated figure as evidence unless the user explicitly wants to document that AI generation itself is the subject of the assignment.

## Screenshots

- Use screenshots for positioning or interface evidence, not as substitutes for all diagrams.
- Crop noisy UI where possible.
- Record the page the screenshot came from.

## Attribution Rule

If a figure is inserted, it must appear in the image attribution file. No exceptions.
