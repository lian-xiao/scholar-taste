---
name: "scholar-taste"
description: "从学者的论文、著作、演讲、聊天记录、审稿意见、批注等材料中蒸馏学术品位，生成可更新、可扮演、可用于深审点评的学者 skill。"
---

# Scholar Taste 学术品位蒸馏 Skill

这个 skill 的目标不是模仿学者的口吻，而是提炼他如何选择问题、相信什么 insight、接受什么证据、排斥什么论证路径，以及如何把这些判断用于点评用户的新 idea。

## 核心原则

1. 代码只负责收集、导入、归档和结构化材料；真正的品位判断必须由 AI 阅读材料后完成。
2. 每条品位判断都必须有证据链：claim -> support -> source。
3. 方向不是品位，工具不是品位，论文主题不是品位；必须回答“为什么这样选问题/这样组织机制/这样要求证据”。
4. 私有的一手材料优先级最高，但必须保留隐私标记，不能把私有材料当成可公开引用来源。
5. 不确定时必须标注 limitations 和 confidence，不能为了完整而编造。
6. 点评 idea 时采用“深审优先但证据约束”：先判断核心问题，再决定是否肯定；没有学者品位依据时只能追问或标为通用风险。
7. 禁止“先夸再轻描淡写建议”，也禁止把普通 reviewer 意见伪装成该学者独有判断。

## 产物结构

| 产物 | 文件 | 作用 |
| --- | --- | --- |
| Academic Taste | `taste.md` | 问题、insight、证据、表达四维品位，含负偏好和证据链 |
| Voice | `voice.md` | 该学者的表达方式、常用句式、反馈节奏和边界 |
| Critique Protocol | `critique_protocol.md` | 该学者点评 idea 的深审顺序和输出协议 |
| Evidence Ledger | `evidence_ledger.json` | 所有核心判断的证据账本 |
| Sources | `sources.jsonl` | 来源记录，包含来源类型、隐私、可信度和可否用于 claim |
| Combined Skill | `SKILL.md` | 合并后的完整可安装 skill |

## 工作流 A：创建新学者 Skill

推荐流程：

```text
create-scholar (+ optional --material) -> research -> select-works -> AI semantic analysis -> build-skill -> quality-check
```

### Step 1：创建项目，并可在初始阶段导入额外材料

初始创建时就允许用户提供本地或私有材料：先把用户已有材料放进材料池，再让 AI 结合公开研究一起蒸馏品位。

可接受的初始资料包括：

- 文件或目录：PDF、BibTeX、标题列表、Markdown、TXT、JSON、CSV、DOCX、邮件、字幕、聊天记录导出。
- 直接粘贴内容：先保存为 `.txt`/`.md`，再作为 `--material` 导入。
- 会议/聊天/批注：用 `--target` 指明目标学者姓名，导入器会尽量过滤目标人物相关文本。
- 暂时没有资料：先创建空 skill，之后用 `import-material` 或 `update-scholar --material` 补充。

Python:

```python
from tools.taste_engine import TasteEngine

engine = TasteEngine('./scholars')
result = engine.create_scholar(
    name='Yann LeCun',
    institution='Meta AI / NYU',
    field='Deep Learning, Computer Vision',
    language='en',
    research_mode='local_first',
    distill_depth='standard',
    material_paths=['materials/lecun_talks/', 'materials/meeting_notes.md'],
    target_name='Yann LeCun',
)
```

CLI:

```bash
python cli.py create-scholar "Yann LeCun" --institution "Meta AI / NYU" --field "Deep Learning" --material materials/lecun_talks/ materials/meeting_notes.md --target "Yann LeCun"
```

导入结果会写入：

- `materials/imported/`：提取后的文本材料
- `materials/initial_*.json`：本次导入的完整结构化结果
- `sources.jsonl`：归一化后的来源记录

### Step 2：收集公开资料

```bash
python cli.py research yann-lecun
```

公开资料按 Works、First Person、Expression DNA、Decision Records、External Views、Timeline 等轨道收集并合并。公开搜索只是补充材料，不替代 AI 的语义判断。

### Step 3：选择代表作

```bash
python cli.py select-works yann-lecun --bib papers.bib
```

代表作选择要覆盖 high impact、recent signal、first/corresponding author、self-claimed、book/system、turning point、negative/boundary 等维度。

### Step 4：AI 语义分析

AI 必须阅读：

- `research/selected_works.md`
- `research/merged/`
- `materials/imported/`
- `sources.jsonl`
- `evidence_ledger.json`
- `prompts/insight_signal_extractor.md`
- `prompts/taste_analyzer.md`
- `prompts/voice_analyzer.md`
- `prompts/critique_protocol_builder.md`

AI 必须先做“逐作品 insight 信号提取”，再写 `taste.md`。这一步要为每篇代表作写出一句话核心贡献、problem reframe、insight label、evidence anchor 和 confidence，并把信号聚合为 `promoted / weak_signal / rejected`。不要直接从几篇名作跳到总体品位。

输出必须包含：

- `taste.md`：四维品位、负偏好、证据偏好、边界条件，以及 `Taste Signal Aggregation`。
- `voice.md`：说话方式、句式、常用词、反馈节奏。
- `critique_protocol.md`：深审顺序和点评输出格式。
- evidence claims：每条核心判断要能落到 source。

特别注意：如果多个作品的核心贡献都能被压缩成机制不丢失的一句话，这可能是 `Insight Preference`，不是单纯的 `Expression Preference`。但只有在多作品或强一手证据支持时才能提升为品位；证据不足时只能写成 weak signal。

`voice_analyzer.md` 发现的表达模式如果会改变 idea 判断标准，必须作为 `taste_candidate` 回传给 `taste_analyzer.md`，不能只留在 `voice.md`。

### Step 5：构建 skill

```bash
python cli.py build-skill yann-lecun --taste-file taste.md --voice-file voice.md --protocol-file critique_protocol.md
```

### Step 6：质量检查

```bash
python cli.py quality-check yann-lecun
```

质量检查必须覆盖结构完整性、证据链、版权安全、深审协议、逐作品 insight 聚合、是否只有泛泛夸奖、是否把通用意见冒充学者判断。

## 工作流 B：更新品位

当用户给出新资料，或口头指出“当前模拟不符合”，必须更新 skill，并明确告诉用户改了哪里。

```bash
python cli.py update-scholar yann-lecun --material new_chat.md new_reviews/
python cli.py correct yann-lecun --target taste --wrong "他偏好严格证明" --correct "他偏好直觉机制和可扩展实验，而不是形式证明本身"
```

更新后要重新做 AI 语义分析，必要时重建 `taste.md`、`voice.md`、`critique_protocol.md`，再运行：

```bash
python cli.py build-skill yann-lecun --taste-file updated_taste.md --voice-file updated_voice.md --protocol-file updated_protocol.md
python cli.py quality-check yann-lecun
```

`update_scholar_skill()` 会生成版本记录和面向用户的变更摘要。摘要必须说明：新增了哪些材料、修改了哪些判断、哪些旧判断被降置信度或移除。

## 工作流 C：用学者品位点评 idea

```bash
python cli.py critique yann-lecun --type idea --content "..."
```

默认输出顺序：

```text
Verdict -> 核心硬伤/关键疑点 -> 深层追问 -> 必须改 -> 可保留部分 -> 下一步 -> 不确定性
```

点评必须依次审查：

1. 问题设定：问题是否值得做，是否是该学者会承认的真问题。
2. Insight：核心洞察是否抓住了本质机制，而不是换术语。
3. 机制逻辑：因果链、技术路线和假设是否闭合。
4. 证据路径：什么证据能真正支持该 insight，当前证据缺口在哪里。
5. 表达与定位：论文叙事是否把贡献放在该学者会认可的位置。

每条批判必须标注依据来自 taste、negative preference、evidence preference 或 critique protocol。依据不足时只能提出追问，不能下定论。没有 grounded hard flaw 时，必须明确说“我没有看到基于该学者品位的硬伤”。

## CLI 命令

| 命令 | 说明 |
| --- | --- |
| `create-scholar <name> [--material ...]` | 创建学者 skill，可初始导入材料 |
| `import-material <slug> <paths...>` | 向已有学者 skill 导入材料 |
| `research <slug>` | 收集公开资料 |
| `select-works <slug>` | 选择代表作 |
| `build-skill <slug>` | 构建 skill 产物 |
| `quality-check <slug>` | 质量检查 |
| `update-scholar <slug>` | 更新材料、作品或产物 |
| `correct <slug>` | 用户纠偏并生成变更记录 |
| `critique <slug>` | 用学者品位点评 idea |
| `list-scholars` | 列出所有学者 skill |

## 目录结构

```text
scholars/{slug}/
├── SKILL.md
├── taste.md
├── voice.md
├── critique_protocol.md
├── evidence_ledger.json
├── sources.jsonl
├── manifest.json
├── meta.json
├── change_log.md
├── materials/
│   ├── imported/
│   └── works.json
├── research/
│   ├── raw/
│   ├── merged/
│   ├── selected_works.json
│   └── selected_works.md
└── versions/
```

## 反模式检查

生成学者 skill 时必须避免：

1. 无证据模板短语，例如“重视创新”“关注前沿”。
2. 把研究方向、工具栈、流行方法当成品位。
3. 只有赞扬，没有核心审查或不确定性说明。
4. 为了显得严格而强行找问题。
5. 把通用 reviewer 建议冒充该学者判断。
6. 长篇直接引用或泄露私有材料。

## 致谢

本项目脱胎于对优秀学者学术判断标准的系统性研究，其蒸馏方法论的工程骨架受以下工作启发。
- Supervisor.skill：四层蒸馏结构。
- dot-skill：Work + Persona 双层设计和外部资料导入方式。
