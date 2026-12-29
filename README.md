# ev-moto-insight · 电动两轮车研发观察

手机断连后，仪表还显示上一个路口的左转提示，骑手怎么知道导航已经停了？

这是一个面向电动两轮车软件研发的 Agent Skill，每期研究一个具体专题，生成 5～10 分钟能读完的中文图文报告。支持原生飞书 AI 云端归档和 Hermes 本地归档，在支持图片消息的会话中还可阅读图文要点。

## 安装到原生飞书 AI

适用于已开通 Skill 导入能力的飞书原生 AI 助手、智能伙伴（Aily）及 AI 同事。无需安装 Hermes 或 Python。通过飞书与 Hermes 机器人对话的用户，请使用后文的 Hermes 安装和本地归档步骤。

已有 `ev-moto-insight.zip` 时直接上传。安装包根目录只需一个 `SKILL.md`。没有安装包时，可[下载 SKILL.md 原文件](https://raw.githubusercontent.com/zhangxu083/ev-moto-insight-skill/main/SKILL.md)，保留文件名，将此文件单独压缩为 `ev-moto-insight.zip`。维护者可在干净的仓库根目录生成安装包，macOS 和 Linux 使用 `python3 -m zipfile -c ev-moto-insight.zip SKILL.md`，Windows 使用 `py -3 -m zipfile -c ev-moto-insight.zip SKILL.md`（没有 `py` 命令时使用 `python -m zipfile -c ev-moto-insight.zip SKILL.md`）。

根据使用的产品选择安装入口。

- Aily 企业工作伙伴可在开发后台的技能管理页面上传 ZIP。有技能安装权限的开发者也可在智能体会话直接上传 ZIP。[官方技能使用指南](https://aily.feishu.cn/hc/1u7kleqg_nto2bybm)
- AI 同事可在管理后台的「能力 > 技能」添加并启用该技能。若有「通过 URL 创建」入口，也可填入仓库地址 `https://github.com/zhangxu083/ev-moto-insight-skill`。官方帮助中心要求飞书 V8.9.13 及以上版本和相应 AI 权益，安装操作还取决于管理员授予的能力配置权限。[官方技能管理指南](https://www.feishu.cn/hc/zh-CN/articles/446245180262)

原生安装与 Hermes 共用一份 [SKILL.md](SKILL.md)。完整仓库另外包含供本地运行时按需读取的 `references/local.md` 和归档脚本，原生 ZIP 无需打包这些文件。

### 首次研究与归档

在飞书 AI 会话中输入以下提示词，将目标地址替换为你授权 AI 读写的知识库父页面或可编辑云文档 URL。

> 使用 ev-moto-insight，研究今天最值得关注的一款国内品牌电动两轮车或其海外版。先读取并核对历史报告，优先考虑近期新品和智能化 AI 落地，生成含实际来源与可信度、图文、竞品差异和研发验收项的报告。归档到【目标知识库父页面 URL 或可编辑云文档 URL】，确认归档内容可读取后，在当前会话展示产品图、研发要点、关键证据链接及可信度理由和可打开的全文链接。

原生飞书 AI 使用平台可用的网页检索、知识库、云文档和图片能力，按用户选定的云端位置先归档后回复。知识库或文档须具备实际的历史读取、写入和回读确认权限。网页检索、历史读取或归档核验受限时，Skill 会说明具体缺项，并在可行时给出未归档草稿。云文档无法嵌入图片时，保留图注和已核实的公开图源链接，并标明缺图。聊天无法展示图片时，返回文字要点、图源链接和已核实的全文链接（如已完成归档）。原生运行只使用已授权的云端资源，无法读取或同步 Mac 等本地归档，也不会自动创建定时任务或主动发送消息。

### 查看并验证已归档报告

> 使用 ev-moto-insight，只读查看【同一个知识库父页面 URL 或云文档 URL】的最新一期研究，在当前会话展示可用的产品图、竞品差异、研发要点和已核对的全文链接。

点开返回的全文链接，应能看到对应期次的报告，并与聊天要点一致。再次执行同日研究也应读取已有报告。同一目标位置的历史用于后续选题去重，切换归档位置时无法自动继承其他位置的历史。

## 研究示例

下面用虚构场景推演仪表导航的实现，图中行为不代表真实品牌。

```mermaid
flowchart LR
    A[路线正常] --> B[连接中断]
    B --> C[提示导航中断]
    C --> D[重连校验路线版本]
    D -->|有效| E[恢复导航]
    D -->|过期| F[丢弃过期提示]
```

竞品横比使用同一口径，记录断连提示的显示位置和重连后恢复导航的条件。

验收时，让仪表先收到新路线，再收到迟到的旧指令。观察仪表是否继续显示新路线，且不回退到旧路线提示。

## 研究什么

- 国内品牌及其海外版，包括九号、雅迪、极核、小牛等品牌的电摩、电轻摩、电动自行车和电助力自行车。
- App、仪表、车控、云端、OTA，以及有实际使用场景的 AI 功能。
- 选题满分 100 分，其中新品时效 40 分、智能化 AI 落地 35 分、研发可复用性 15 分、可信关注度 10 分。
- 每期包含产品或场景图片（注明来源）、软件调用链或状态流、异常场景与验收、同口径竞品对比和具体研发机会。软件链路使用 Mermaid 绘制，原生飞书不支持 Mermaid 时可使用原生流程图或简短箭头链路。原生飞书无法嵌入图片时，保留图注和已核实的公开图源链接，并标明图片未嵌入。无法确认图源时说明缺失原因。
- 同一车型可以连载手机钥匙、仪表导航、OTA 等不同专题。选题前读取历史，同专题重访需要可核实的新证据和此前未讲过的要点。

## 数据来源与采集权重

飞书原生与 Hermes 共用以下公开资料检索权重。每次调研先按六个方向安排相对检索精力，再按专题需要和实际可用的证据调整。

| 检索方向 | 权重 | 示例（20 份精力） | 优先来源 | 可以支持的结论 |
| --- | ---: | ---: | --- | --- |
| 官方新品与功能发布 | 25% | 5 份 | 厂商官网、品牌官方微信公众号、发布会及海报、官方新闻稿、海外官网（如小牛德国官网）、公开零售页面 | 发布状态、市场与配置范围、公开宣称的功能。零售页只能证明页面标示的状态 |
| AI 智能化及技术方案 | 25% | 5 份 | 智能化供应商官网（仪表方案、语音助手、AI、车联网）、国家知识产权局、Google Patents | 供应商技术方案和公开专利。量产实装仍需对应车型与版本的证据 |
| App、车控、OTA 功能迭代 | 20% | 4 份 | App Store、各安卓应用市场、App 更新日志、用户手册、OTA 公告、品牌售后帮助中心、海外版说明书 | 更新内容、操作步骤、支持条件和版本范围。实际可用性结合实装证据判断 |
| 真实车主反馈与痛点 | 15% | 3 份 | 小红书、抖音、B站、九号和小牛等品牌车主社区、公开投诉渠道、海外 YouTube、Reddit | 具体车型、版本和使用场景中的反馈及异常线索。个案无法确定普遍性 |
| 竞品实测与横向对比 | 10% | 2 份 | 摩托范、机车网、电摩之家、IT之家、极果、Zennew、eMotoFine、懂车帝、汽车之家摩托车频道、牛摩网、独立媒体与产品实测文章 | 车型库核对具体车型配置与参数。实测效果和竞品差异须有可核实的测试过程、条件和结果 |
| 法规及行业战略 | 5% | 1 份 | 工信部车型公告、全国认证认可信息公共服务平台（CCC）、全国标准信息公共服务平台、企业财报、投资者交流记录、新浪财经 | 申报参数、认证或标准的适用范围、企业公开披露与行业动向。上市和功能落地另查 |

20 份仅用于说明相对精力比例。检索调用次数、收集条数和实际引用数按证据需要决定，无需凑数。上述权重与选题评分（40/35/15/10 分）独立，可信度按具体证据的支持范围判断。

只采用可以匿名打开并回查原文的公开资料。遇到登录、付费、验证码、复杂鉴权或其他访问限制时，跳过该资料，使用可核实的公开替代来源。遵守网站访问限制，不绕过鉴权，不使用外部账号或凭据，不要求用户登录资料网站。转载或搜索摘要可用于寻找原文，只有实际查证的内容才能成为证据。云端归档仅使用用户已授权的飞书资源与现有连接器，Hermes 依照本地归档约定执行。

### 来源与可信度

每期报告的文末包含「来源与可信度」一节，正文关键事实用 `[S1]`、`[S2]` 等标识关联实际查阅且采用的来源。每条记录真实页面标题、发布者、直达原文链接、发布日期或更新时间（页面未提供时写明）、查阅日期，以及具体市场、车型、版本或测试场景和所支持的事实。按证据对具体主张的支持程度标记高、中、低及理由。

- **高**。官方原始且适用范围明确的公告、手册、更新日志，或条件清晰的独立实测和交叉验证资料，能直接支持所述事实。
- **中**。可回查的媒体报道、单一实测或具体车主反馈，可以支持限定范围内的现象，仍需更多证据确认。
- **低**。能查到原文的零散反馈、条件不明观察等，只作为线索，相关推测标为待验证。

同一来源对不同主张的可信度可能不同，官方宣传本身可确认公开宣称的内容，实际可用性需要实装证据。同源转载归为一组证据，独立验证需有不同原始材料。资料冲突时列明来源、日期、适用范围和差异，暂无法解决的问题标为待验证。简述实际检索范围以及关键受限渠道或证据缺口，未采用或无可核实原文的来源不列入证据。证据不足以形成有新发现的研究时，改选题或停止归档。

以下用已查阅的公开新闻稿示范如何呈现证据和可信度。

> 小牛电动在发布会新闻稿中宣布“小牛同学”Beta 版已全面上线公测，并介绍 NXT2 搭载该功能（[S1]）。在售全系实装范围和真实离线表现仍需验证。
>
> **来源与可信度**
>
> [S1] [小牛电动举办2026科技新品发布会，开启“造AI好车”新十年](https://www.niu.com/newsroom/130)｜小牛电动官网媒体中心｜发布 2026-03-17｜查阅（上海）2026-12-29｜中国发布会语境，NXT2 与“小牛同学”Beta 公测公告｜高（原始官方稿可确认厂商宣布公测，实际使用效果仍需独立证据）

新研究在会话中也展示关键证据链接、可信度及简短理由。飞书原生归档完成后提供已核验的全文链接，Hermes 提供期次及标题便于查看本地全文。已归档报告保持只读，回看时如实说明当时的来源和证据限制。旧报告缺少可信度评级或日期时，说明历史记录缺项，不补造评级或修改原文。

## 安装到 Hermes

支持 macOS、Linux 和 Windows，使用 Python 3.9+ 和 Git。发布报告需安装 `requirements.txt` 中的 Pillow（10.4.0 或以上，支持 WebP）。`history` 只使用 Python 标准库，无需另行安装时区数据。macOS 上没有 Pillow 时，普通归档可使用系统自带的 `/usr/bin/sips` 验证图片。

Hermes Agent 需要能访问公开网页、读写本地文件、执行 Python 命令并预览图片，还需要能获取产品图或绘制示意图。以 Hermes 的默认 Skill 目录为例，首次安装时执行以下命令。单独使用归档脚本时，也可以将仓库克隆到其他目录。

macOS 和 Linux（Shell）

```bash
mkdir -p "$HOME/.hermes/skills"
git clone https://github.com/zhangxu083/ev-moto-insight-skill.git "$HOME/.hermes/skills/ev-moto-insight"
cd "$HOME/.hermes/skills/ev-moto-insight"
python3 -m venv "$HOME/.venvs/ev-moto-insight"
issue_python="$HOME/.venvs/ev-moto-insight/bin/python"
"$issue_python" -m pip install -r requirements.txt
"$issue_python" -c "from PIL import features; assert features.check('webp')"
```

Windows（PowerShell）

```powershell
New-Item -ItemType Directory -Force -Path "$HOME/.hermes/skills" | Out-Null
git clone https://github.com/zhangxu083/ev-moto-insight-skill.git "$HOME/.hermes/skills/ev-moto-insight"
Set-Location "$HOME/.hermes/skills/ev-moto-insight"
py -3 -m venv "$HOME/.venvs/ev-moto-insight"
$issue_python = "$HOME/.venvs/ev-moto-insight/Scripts/python.exe"
& $issue_python -m pip install -r requirements.txt
& $issue_python -c "from PIL import features; assert features.check('webp')"
```

Windows 没有 `py` 命令时，使用 `python -m venv "$HOME/.venvs/ev-moto-insight"`。最后一个命令检查 Pillow 能否使用 WebP，正常时没有输出，非零退出时需检查依赖。Python 依赖安装在仓库外的独立虚拟环境中，Hermes 调用归档脚本时可以直接使用该环境的解释器。

在临时目录检查归档脚本能否正常读取历史，继续使用当前终端中的 `issue_python`。

```bash
test_root="$(mktemp -d)"
"$issue_python" scripts/issue.py history --root "$test_root"
```

```powershell
$test_root = Join-Path ([System.IO.Path]::GetTempPath()) ("ev-moto-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $test_root | Out-Null
& $issue_python scripts/issue.py history --root $test_root
```

自检通过时返回 JSON，其中 `date` 是当天上海日期，`issues` 是空数组。若未返回这两个字段，或 `issues` 不是空数组，需检查命令输出。

## 开始第一次研究（Hermes / 本地）

在 Hermes 对话中输入以下提示词。

> 使用 ev-moto-insight，研究今天最值得关注的一款国内品牌电动两轮车或其海外版。优先考虑近期新品与智能化 AI 落地，选择一个能拆解的软件功能专题，附实际来源与可信度、图文、竞品对比和研发验收项。使用 `~/ev-moto-research` 作为归档根目录。完成后在这个对话里直接展示产品图、研发要点、关键证据链接及可信度理由。

Agent 负责联网调研、阅读历史、判断证据、准备图文稿。公开资料不足以支持一期有新发现的研究时，Agent 会停止归档。Python 脚本负责读取归档记录，校验本地图片和报告格式，检查重复内容并保存报告。归档脚本还会拒绝用不同稿件覆盖同一天的报告。

归档脚本省略 `--root` 时使用 `~/KnowledgeBase/02-Wiki/电动两轮车产品研究`。如果你没有现有知识库，也没有指定其他目录，Skill 会选择 `~/ev-moto-research` 作为独立归档目录，并显式传入 `--root`。归档产物如下。

```text
<归档根目录>/
└── YYYY-MM-DD/
    ├── 两轮车研究-YYYY-MM-DD.md
    └── assets/
        └── <本期图片文件>
```

归档以 Markdown 及同层 `assets/` 图片为准，`history` 直接从 Markdown 读取归档信息，省去维护数据库副本的空间。Pillow 支持 WebP 时，Skill 默认对新增报告使用 `publish --compact` 尝试压缩图片。手动执行脚本时，普通 `publish` 按原始字节保存图片。

使用现有知识库时，Agent 按知识库的 `AGENTS.md`（如存在）维护索引和日志。使用独立归档目录时，无需创建知识库索引或日志。当前 Skill 不会主动推送微信、飞书或创建定时任务。定时调用与消息投递可以由 Hermes 另行配置并授权。

## 查看已归档报告（Hermes / 本地）

在 Hermes 的微信或飞书对话中输入以下提示词，也可以将「最新一期」换成指定日期或期次。

> 使用 ev-moto-insight，给我看最新一期的产品图、竞品差异和研发要点。在这个对话里展示，归档根目录使用 `~/ev-moto-research`。

如果当天已经归档，主动请求当天的研究也会直接读取原报告。查看已有报告只读归档。回复包含本期发现、关键竞品差异、研发实现思路和一个具体验收场景。如果图片消息可用，Hermes 在当前会话将 1～2 张归档图片作为原生图片附件展示，按图 1、图 2 标明图注。文字与图片可能分条抵达，文字本身也可独立阅读。

微信使用短行纯文字和关键公开来源 URL。飞书支持简短标题、列表和可点击的公开原文链接。两种会话都只需用期次和标题定位全文，本机路径仅供本地终端查看。无法展示图片时返回文字要点。自动执行新归档后仍返回摘要和报告路径，同日重复执行时继续抑制重复发布。

## 命令与测试（Hermes / 本地）

在 Skill 目录查看指定归档根的历史。如果重新打开了终端，先按安装步骤设置 `issue_python`。

```bash
"$issue_python" scripts/issue.py history --root "$HOME/ev-moto-research"
```

```powershell
& $issue_python scripts/issue.py history --root "$HOME/ev-moto-research"
```

按日期只读查看一期报告。将示例日期替换为实际归档日期。

```bash
"$issue_python" scripts/issue.py preview 2027-01-01 --root "$HOME/ev-moto-research"
```

```powershell
& $issue_python scripts/issue.py preview 2027-01-01 --root "$HOME/ev-moto-research"
```

`preview` 返回 `date`、报告绝对路径 `path`、`summary` 和 `images`。`images` 按正文顺序去重，每项有图片描述 `alt` 和实际归档文件绝对路径 `path`。在命令行可用这些路径定位本地图片。

Agent 通常会自动完成归档。如果你已经按规定格式准备好 `DRAFT.md` 和同层 `assets/`，可以手动执行发布。将示例中的草稿路径替换为实际路径。

```bash
"$issue_python" scripts/issue.py publish /path/to/DRAFT.md --root "$HOME/ev-moto-research" --compact
```

```powershell
& $issue_python scripts/issue.py publish "C:/path/to/DRAFT.md" --root "$HOME/ev-moto-research" --compact
```

`--compact` 将 JPEG、PNG 图片尝试转换为质量参数为 88 的 WebP，保留分辨率，并在转换后文件更小时才采用。原本是 WebP 的图片直接保留。脚本自动更新归档正文的图片引用，并在转换成功时记录源稿指纹 `ev_moto_source_sha256`，草稿中不要填写该字段。重编码可能损失细节，含小字、仪表界面等重要细节的图片，应先在独立临时归档中预览，结束后清理此次试发布的副本。希望保持原始图片字节时，去掉 `--compact`。两种方式均无需迁移以前归档的报告或图片。

`history`、`preview` 和 `publish` 使用同一个 `--root`。省略 `--root` 即使用默认归档根目录。`publish` 成功时返回 `published` 和本期 `images`，其中的文件路径为实际归档后的路径（含压缩转换后的文件名）。同日相同稿件返回 `already_published`。重试同一稿件时沿用相同的解释器及发布参数。校验或去重失败时会输出原因，归档拒绝覆盖当天的其他内容。Windows 的归档根目录会保留 `.ev-moto-insight.lock` 文件，用于协调并发发布。

在 Skill 目录运行单元测试。测试使用临时归档目录。

```bash
"$issue_python" -B -m unittest discover -s tests -v
```

```powershell
& $issue_python -B -m unittest discover -s tests -v
```

测试覆盖历史读取、同日重试、专题与已讲要点去重、图片校验和并发归档。正常输出应包含实际运行的用例并以 `OK` 结束。`FAILED` 或 `Ran 0 tests` 表示测试未通过。

完整的选题规则、报告要求和飞书原生执行约定见 [SKILL.md](SKILL.md)。本地草稿格式、归档和会话图片展示约定见 [references/local.md](references/local.md)。
