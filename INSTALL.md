# 由 Agent 安装并验收 DueDone

从技能根目录执行。安装完整技能时验证三种格式。用户只要一种时，仅准备该格式和共用依赖。解压 ZIP 或复制技能文件不会自动执行脚本，安装它的 Agent 负责执行以下步骤。安装后重启 Codex 以发现新技能。

## Windows

```powershell
.\scripts\windows_env.ps1 -Install -Format all
```

1. 使用当前账号。优先使用已有 Python 3.10+，包括宿主提供的运行时。脚本跳过 Microsoft Store 占位程序，缺少解释器时尝试用 WinGet 在用户目录安装 Python 3.12。受限环境可指定 `-PythonPath`。若 WinGet 不可用，由 Agent 使用本机可信的软件源准备 Python 与 venv。
2. 脚本创建或复用 `$CODEX_HOME/venvs/duedone`，默认位于 `~/.codex/venvs/duedone`。可传 `-Venv`。实际导入文档和渲染组件，缺失时用同一解释器安装 `requirements.txt`，执行 `pip check`。避免污染项目环境。单独的 `-Install` 仅准备基础环境，适合在写作设置提交前运行。
3. 按需把 `all` 换成 `docx`、`typst` 或 `latex`。先试导出，再修复失败的格式。Windows 支持以下选择。

| 格式 | 缺项时的处理 |
| --- | --- |
| DOCX | 自动检查 LibreOffice、Microsoft Word 和 WPS 文字。指定应用时加 `-Office word`、`wps` 或 `libreoffice`。指定 Word 或 WPS 后不得替换。没有可用接口时，优先使用用户目录中的便携 LibreOffice。在已获系统软件安装授权时，Agent 用 `-Install -Format docx -AllowSystemInstall` 通过 WinGet 安装 LibreOffice 并重新测试。 |
| Typst | 在专用环境安装校验过的官方 Windows 版。缺少中文字体时，下载 Noto Sans CJK SC 和许可证供本环境使用。学校指定字体仍需单独核对。 |
| LaTeX | 使用已有的 latexmk 和 XeLaTeX。缺少可用工具链时，下载约 247 MB 的 TinyTeX ZIP，解压并用其中的 tlmgr 安装中文及参考文献宏包，不修改系统 TeX。安装路径有中文时优先放在 `%LOCALAPPDATA%\DueDone`。若该路径也有中文，请用可写的短英文 `-Venv`。 |

4. 新终端运行 `.\scripts\windows_env.ps1`，自定义环境要带上原 `-Venv`。脚本只调整本进程环境变量。如果 PowerShell 脚本受限，用可用的 Python 3.10+ 执行 `python -X utf8 scripts/bootstrap.py --format all`，后续用输出的专用解释器绝对路径运行技能脚本。不要修改系统执行策略。

## macOS 与 Linux

```sh
python3 scripts/bootstrap.py --format all
. "${CODEX_HOME:-$HOME/.codex}/venvs/duedone/bin/activate"
```

同样支持 `--format docx`、`typst`、`latex` 和 `--venv`。脚本负责 Python 环境和导出验收。缺少外部工具由 Agent 识别可用包管理器、系统版本、架构和权限后安装，随后再验证。优先复用已安装的 LibreOffice、Typst、TeX Live 和中文字体。macOS 可用 Homebrew，Linux 可用发行版软件源。Debian 系可按缺项安装 `python3-venv`、`libreoffice-writer`、`latexmk`、`texlive-xetex`、`texlive-lang-chinese`、`texlive-latex-extra`、`texlive-bibtex-extra` 和 `fonts-noto-cjk`。检查 Typst 能否输出 JSON 依赖清单。

## 验收与恢复

- 确认退出码为 0、目标格式均出现 `"ok": true` 和有效页数。脚本用内置样例实际导出，核对中文文本和页面图像。DOCX 要记录实际应用和警告。可单独运行 `python scripts/check_environment.py --format docx --verify --json`，全量检查用 `--strict --verify --json`。报告原件另按[验收清单](references/report-qa-checklist.md)复核。
- 失败时只修复对应项，重跑同一命令。保留原件和可用环境，不擅自覆盖非空目录。下载失败时检查网络、代理和已配置的 pip 源。离线 wheel 可用 `PIP_NO_INDEX` 与 `PIP_FIND_LINKS`。`DUEDONE_CACHE` 可指向已下载的官方 ZIP 和字体文件目录，文件名和 SHA-256 见 [portable_tools.py](scripts/portable_tools.py)。TeX 宏包另需可用的仓库。禁止跳过校验。
- 仅在授权、网络或许可证确实阻塞时说明具体缺项，继续其他可用格式。不要把项目特定的模型运行库装进技能环境。浏览器审阅无需 Node 或 Playwright。详见 [Windows 运行与恢复](references/windows-runtime.md)。
