# Workflow

SKILL.md is the authoritative workflow and repair budget. This reference only covers conditional branches; do not load it for routine tasks.

## Experiments

Verify the required behavior on the chosen runtime. Linux-specific tasks require Linux/WSL or an existing VM/remote runtime; macOS POSIX compatibility is not proof of Linux equivalence. Use saved data/logs for report rebuilds. Long jobs run independently of the session. Missing results remain missing; never invent them.

## Screenshots

Capture the intended visible application/page/terminal with enough context. Preserve raw captures before annotation. Inspect for login/error/CAPTCHA/wrong-tab captures. PDF page renders and images made from logs are not real application screenshots.

## Project reports

Use [project evidence rules](source-quality.md#project-evidence). Only cited external sources go in a bibliography. Local file evidence remains in the run record.

## Visual planning

[Choose and insert useful figures](figures-and-diagrams.md) with the outline. Draw verified workflows and data plots even with image generation disabled. Respect text-only requests and limits on total figures. Integrate each figure with its first discussion and interpret it. Inspect the actual page at reading size.

## AI figures

[Choose the drawing method per figure](figures-and-diagrams.md#先判断画法). Draw geometry, timelines and topology directly even if AI is allowed. For suitable conceptual subjects with explicit opt-in, count and vector choice, use [the prompt guide](ai-image-prompting.md). Start from the agreed voice and the supporting paragraph. Generate with the available built-in tool. For vector requests, [reconstruct each figure](ppt-figure-reconstruction.md) after generation. Verify the inserted result. Check only real data, logs and captures as experimental evidence.

## Browser review

Start [local setup](live-review.md#setup) with a layout sample before writing a new report. [Show draft text and figures](live-review.md#drafting) from the first section, check for guidance as you write and address it before publishing the first PDF in the same session. Keep the current agent waiting between rounds. Act on a confirmed batch, use the original PDF boundaries for page insertions and honor the requested illustration method. Explicit completion selects the exact source and PDF for delivery.

## Completion

Use the selected-format build and relevant QA. Follow `multi-agent-workflow.md` for adaptive delegation and first-use settings. The assigned reviewer covers the actual full artifact once; repairs cover affected content and downstream pagination/references. Do not add a Superpowers chain or duplicate main-agent review. Stop when checks pass or the shared budget/blocker requires a pending handoff. Preserve source and state limitations accurately.
