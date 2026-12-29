# ev-moto-insight · 电动两轮车研发观察

手机断连后，仪表还显示上一个路口的左转提示，骑手怎么知道导航已经停了？

这是一个面向电动两轮车软件研发的 Agent Skill，每期研究一个具体专题，生成 5～10 分钟能读完的中文图文报告。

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
- 每期包含产品或场景图片、Mermaid 软件链路、异常场景与验收、同口径竞品对比和具体研发机会。
- 同一车型可以连载手机钥匙、仪表导航、OTA 等不同专题。选题前读取历史，同专题重访需要可核实的新证据和此前未讲过的要点。

## 安装到 Hermes

需要 macOS、Python 3.9+、Git 和 Hermes。归档脚本使用 Python 标准库及 macOS 自带的 `/usr/bin/sips`，无需安装第三方 Python 库。Agent 需要能访问公开网页、读写本地文件、执行 Python 命令并预览图片，还需要能获取产品图或绘制示意图。

首次安装时执行以下命令。

```bash
mkdir -p "$HOME/.hermes/skills"
git clone https://github.com/zhangxu083/ev-moto-insight-skill.git "$HOME/.hermes/skills/ev-moto-insight"
```

在临时目录检查归档脚本能否正常读取历史。

```bash
cd "$HOME/.hermes/skills/ev-moto-insight"
test_root="$(mktemp -d)"
python3 scripts/issue.py history --root "$test_root"
```

自检通过时返回 JSON，其中 `date` 是当天上海日期，`issues` 是空数组。若未返回这两个字段，或 `issues` 不是空数组，需检查命令输出。

## 开始第一次研究

在 Hermes 对话中输入以下提示词。

> 使用 ev-moto-insight，研究今天最值得关注的一款国内品牌电动两轮车或其海外版。优先考虑近期新品与智能化 AI 落地，选择一个能拆解的软件功能专题，附公开来源、图文、竞品对比和研发验收项。让 `history` 和 `publish` 都使用 `~/ev-moto-research` 作为归档根目录，不要写入默认知识库。完成后返回摘要和报告路径。

Agent 负责联网调研、阅读历史、判断证据、准备图文稿。公开资料不足以支持一期有新发现的研究时，Agent 会停止归档。Python 脚本负责读取归档记录，校验本地图片和报告格式，检查重复内容并保存报告。归档脚本还会拒绝用不同稿件覆盖同一天的报告。

默认归档根目录为 `~/KnowledgeBase/02-Wiki/电动两轮车产品研究`。你可以在提示词中指定其他位置，上面的例子使用 `~/ev-moto-research`。归档产物如下。

```text
<归档根目录>/
└── YYYY-MM-DD/
    ├── 两轮车研究-YYYY-MM-DD.md
    └── assets/
        └── <本期图片文件>
```

使用现有知识库时，Agent 按知识库的 `AGENTS.md`（如存在）维护索引和日志。归档成功后会返回报告绝对路径和摘要。当前 Skill 不会主动推送微信或创建定时任务。定时调用与消息投递可以由 Hermes 另行配置并授权。

## 命令与测试

在 Skill 目录查看指定归档根的历史。

```bash
python3 scripts/issue.py history --root "$HOME/ev-moto-research"
```

Agent 通常会自动完成归档。如果你已经按规定格式准备好 `DRAFT.md` 和同层 `assets/`，可以手动执行发布。将 `/path/to/DRAFT.md` 替换为草稿实际路径。

```bash
python3 scripts/issue.py publish /path/to/DRAFT.md --root "$HOME/ev-moto-research"
```

`history` 和 `publish` 使用同一个 `--root`。省略 `--root` 即使用默认归档根目录。`publish` 成功时返回 `published`，同日相同稿件返回 `already_published`。校验或去重失败时会输出原因。

在 Skill 目录运行单元测试。测试使用临时归档目录。

```bash
python3 -B -m unittest discover -s tests -v
```

测试覆盖历史读取、同日重试、专题与已讲要点去重、图片校验和并发归档。正常输出应包含实际运行的用例并以 `OK` 结束。`FAILED` 或 `Ran 0 tests` 表示测试未通过。

完整的选题规则、报告格式和归档约定见 [SKILL.md](SKILL.md)。
