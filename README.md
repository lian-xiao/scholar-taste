<div align="center">

# 🎓 scholar-taste（学者品位.skill）

> *"他不是只会说「你要讲一个故事」，他是这样判断什么值得被讲成一个故事的。"*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://python.org)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![AgentSkills](https://img.shields.io/badge/AgentSkills-Standard-green)](https://agentskills.io)

**从学者的论文、著作、演讲、审稿意见中蒸馏学术品位，生成可扮演、可深审、可进化品位的学者 skill。**

<br />

输入学者的公开资料 + 一手素材
生成四层结构：**Academic Taste + Voice + Critique Protocol + Evidence Ledger**
不只是模仿口吻——是重建他们判断「什么值得做」的内在标准。

[功能特性](#功能特性) · [效果示例](#效果示例) · [安装](#安装) · [使用](#使用) · [项目结构](#项目结构)

</div>

***

## 功能特性

### 1) 学术品位蒸馏，不是语气克隆

scholar-taste 的目标不是模仿学者说话，而是提炼他们**如何选择问题、相信什么 insight、接受什么证据、排斥什么论证路径**。

| 我们做这个                     | 我们不做这个      |
| ------------------------- | ----------- |
| 他为什么认为 SimSiam 比 MoCo 更优雅 | 他写论文喜欢用什么字体 |
| 他接受什么样的实验证据才算「够」          | 他回复学生时打几个字  |
| 否掉一个 idea 时他的判断链是什么       | 他组会喜欢坐哪个位置  |

### 2) 四维品位模型

| 维度                        | 问题                | 示例                                            |
| ------------------------- | ----------------- | --------------------------------------------- |
| **Problem Preference**    | 他偏好什么样的问题？回避什么？   | Yann LeCun：范式级问题（学习的本质信号从哪来），不信任 benchmark 涨点 |
| **Insight Preference**    | 他认为什么是好的 insight？ | 何恺明：极简机制——用 1-2 行公式解决根本矛盾                     |
| **Evidence Preference**   | 他信任什么样的证据？        | 谢赛宁：受控消融实验——每一步只改一个变量                         |
| **Expression Preference** | 他偏好什么学术表达？        | LeCun：挑衅性类比 + 路线声明式标题                         |

### 3) 四层产物结构

| 产物                    | 文件                     | 作用                                   |
| --------------------- | ---------------------- | ------------------------------------ |
| **Academic Taste**    | `taste.md`             | 四维品位、负偏好、品位演化、评价问题链                  |
| **Voice**             | `voice.md`             | 表达方式、典型句式、反馈节奏、允许/禁止短语               |
| **Critique Protocol** | `critique_protocol.md` | 深审门禁、内部判断顺序、反过度批评检查                  |
| **Evidence Ledger**   | `evidence_ledger.json` | 每条品味判断的证据链（claim → support → source） |

### 4) 证据驱动，拒绝模板短语

每条品味判断必须有可追溯的证据链：

```json
{
  "claim": "SimSiam 通过 stop-gradient 证明 SSL 不需要负样本、动量编码器、大 batch",
  "support": [
    {
      "source": "SimSiam (CVPR 2021)",
      "anchor": "消融中逐个移除组件，展示不崩溃"
    }
  ],
  "confidence": "high"
}
```

杜绝「重视创新」「关注前沿」「要求严谨」等没有证据锚点的模板短语。

### 5) 持续进化

- **追加素材 → 增量 merge**：新资料不覆盖已有结论，而是追加、修正、降置信度
- **对话纠偏**：一句「他不会这样判断」立即写入 correction 层
- **版本管理**：每次更新自动存档，可回滚到任意历史版本

### 6) 已蒸馏学者

| 学者             | 核心品位                | 代表作                           |
| -------------- | ------------------- | ----------------------------- |
| **何恺明**        | 极简机制——用最简单的公式解决根本矛盾 | ResNet, Faster R-CNN, MAE     |
| **Yann LeCun** | 自监督世界模型为智能之本        | LeNet, Siamese Networks, JEPA |
| **谢赛宁**        | 受控实验驱动的极简颠覆         | SimSiam, ConvNeXt, DiT        |

***

## 效果示例

> 输入：何恺明的论文、代码、访谈、审稿意见 → 生成 `scholar-何恺明` skill

**场景一：用何恺明的品位点评新 idea**

```text
用户         ❯ 我有一个 idea：用 MoE 增强 ResNet，每个 block 动态选择专家

何恺明.skill  ❯ 
  Verdict: ⚠️ 需要更清晰的机制论证
  
  核心疑点：
  这个 idea 的核心 insight 是什么？如果只是 "用更多的参数换更好的性能"，
  这不是一个机制洞察，而是一个工程选择。
  
  深层追问：
  1. 动态路由解决了 ResNet 的什么根本矛盾？
  2. 如果去掉 ResNet（换成 plain net），MoE 还成立吗？
  3. 最简可行版本是什么？是一个 block 还是整个网络都需要 MoE？
  
  依据：His insight preference → mechanism_minimal.
  He asks: "What problem does this mechanism fundamentally solve?",
  not "How much gain can we get?".
```

**场景二：用 LeCun 的品位点评学习范式**

```text
用户         ❯ 我想用 RLHF 来微调视觉模型，让模型学会「好的图像生成」

LeCun.skill  ❯ 
  Verdict: ⚠️ 学习信号来源有根本问题
  
  核心疑点：
  为什么需要人类反馈（RLHF）来定义 "好"？"好" 的定义应该来自图像世界
  本身的结构——一致性、自然性、物理合理性。引入 RL 信号是绕路，不是捷径。
  
  深层追问：
  1. 如果去掉人类反馈，这个学习方法还能学到有用的表示吗？
  2. 学习信号的最纯粹来源是什么？剥离 RL 后还剩什么？
  
  依据：His core taste → Self-Supervised World Model.
  "If intelligence is a cake, RL is just the cherry on top."
```

**场景三：用谢赛宁的品位做消融审查**

```text
用户         ❯ 我改动了 A、B、C 三个组件，最终涨了 3 个点

谢赛宁.skill  ❯ 
  核心问题：你无法区分 A、B、C 各自的贡献。
  
  消融要求：
  1. 只改 A 不改 B、C → 效果是多少？
  2. 只改 B → 效果是多少？
  3. 只改 C → 效果是多少？
  4. 如果 baseline 也做同样的训练配方优化，差距还剩多少？
  
  依据：His evidence preference → ablation completeness.
  他的每一个代表作都有 "每行一个改动" 的消融表。
```

***

## 安装

### 依赖

```bash
pip install -r requirements.txt
```

> Runtime 无强制的第三方依赖。可选：`pdfplumber`（PDF 提取）、`python-docx`（DOCX 提取）。

***

## 使用

### 完整工作流

```text
create-scholar → research → select-works → AI 语义分析 → build-skill → quality-check
```

### Step 1：创建学者项目

```bash
# 最简创建
python cli.py create-scholar "Yann LeCun" --institution "Meta AI / NYU" --field "Deep Learning"

# 带材料导入
python cli.py create-scholar "何恺明" \
  --material materials/papers/ materials/interviews/ \
  --target "何恺明"
```

导入材料类型：PDF、BibTeX、Markdown、TXT、JSON、CSV、DOCX、邮件、聊天记录、字幕。

### Step 2：收集公开资料

```bash
python cli.py research yann-lecun
```

按 Works、First Person、Expression DNA、Timeline 等多轨道收集并合并。

### Step 3：选择代表作

```bash
python cli.py select-works yann-lecun --bib papers.bib
```

覆盖 high impact、recent signal、first-author、turning point 等维度。

### Step 4：AI 语义分析

AI 阅读材料后撰写：

- `taste.md`：四维品位、负偏好、品位演化、边界条件
- `voice.md`：表达方式、句式、反馈节奏
- `critique_protocol.md`：深审顺序和点评输出格式
- `evidence_ledger.json`：每条判断的证据链

### Step 5：构建 skill

```bash
python cli.py build-skill yann-lecun
```

### Step 6：质量检查

```bash
python cli.py quality-check yann-lecun
```

### CLI 命令总览

| 命令                                       | 说明                 |
| ---------------------------------------- | ------------------ |
| `create-scholar <name> [--material ...]` | 创建学者 skill，可初始导入材料 |
| `import-material <slug> <paths...>`      | 向已有学者 skill 追加材料   |
| `research <slug>`                        | 收集公开资料             |
| `select-works <slug>`                    | 选择代表作              |
| `build-skill <slug>`                     | 构建最终 skill 产物      |
| `quality-check <slug>`                   | 质量检查               |
| `update-scholar <slug>`                  | 更新材料并重分析           |
| `correct <slug>`                         | 用户纠偏并写入矫正层         |
| `critique <slug> --content "..."`        | 用学者品位点评 idea       |
| `list-scholars`                          | 列出所有学者 skill       |

***

## 项目结构

```text
scholar-taste/
├── SKILL.md                          # skill 入口（AgentSkills 标准）
├── cli.py                            # CLI 入口
├── prompts/                          # 提示词系统
│   ├── intake.md                     #   信息摄入
│   ├── taste_analyzer.md             #   品位分析
│   ├── voice_analyzer.md             #   表达风格分析
│   ├── critique_protocol_builder.md  #   点评协议构建
│   ├── insight_signal_extractor.md   #   逐作品 insight 信号提取
│   ├── source_audit.md               #   来源审计
│   ├── merger.md                     #   增量合并逻辑
│   ├── correction_handler.md         #   对话纠偏处理
│   ├── scholar_skill_builder.md      #   skill 构建
│   ├── validation.md                 #   验证规则
│   └── research_plan.md              #   研究计划
├── references/                       # 参考规范
│   ├── academic_taste_framework.md   #   学术品位框架定义
│   ├── generated_skill_schema.md     #   生成产物 schema
│   └── scholar_skill_template.md     #   skill 模板
├── tools/                            # Python 工具
│   ├── taste_engine.py               #   核心引擎
│   ├── source_collector.py           #   公开资料收集
│   ├── evidence_ledger.py            #   证据账本管理
│   ├── quality_check.py              #   质量检查
│   ├── material_importer.py          #   材料导入
│   ├── scholar_skill_writer.py       #   skill 文件管理
│   ├── change_reporter.py            #   变更报告
│   ├── idea_evaluator.py             #   idea 评价
│   └── paper_fetcher.py              #   论文获取
├── scholar-taste-output/
│   └── scholars/                     # 生成的所有学者 skill
│       └── {slug}/
│           ├── SKILL.md              #   合并后的完整 skill
│           ├── taste.md              #   学术品位
│           ├── voice.md              #   表达风格
│           ├── critique_protocol.md   #   点评协议
│           ├── evidence_ledger.json  #   证据账本
│           ├── sources.jsonl         #   来源记录
│           ├── manifest.json         #   产物清单
│           ├── meta.json             #   元数据
│           ├── change_log.md         #   变更日志
│           ├── materials/            #   原始材料
│           ├── research/             #   研究中间产物
│           └── versions/             #   历史版本
└── requirements.txt
```

***

## 核心原则

1. **代码只做工程，AI 做判断**：工具负责收集、导入、归档和结构化材料；真正的品位判断必须由 AI 阅读材料后完成。
2. **每一条品味判断必须有证据链**：claim → support → source，不可追溯的品味判断视为不可靠。
3. **方向不是品位，工具不是品位**：知道「他做对比学习」不等于知道他「为什么这样选问题」。
4. **私有材料优先级最高**，但必须保留隐私标记，不能在产物中泄露私有内容。
5. **不确定时必须标注 limitations 和 confidence**，不能为了完整而编造。
6. **点评 idea 深审优先但证据约束**：先判断核心问题再决定是否肯定；没有学者品位依据时只能追问或标为通用风险。
7. **禁止把普通 reviewer 意见伪装成该学者独有判断**，也禁止「先夸再轻描淡写建议」。

***

## 反模式检查

生成学者 skill 时必须避免：

| ❌ 错误                 | ✅ 正确                                                          |
| -------------------- | ------------------------------------------------------------- |
| 「他重视创新和严谨」           | 「他偏好那种把看似不同问题统一到一个框架的 insight」                                |
| 「他关注大模型」             | 「他认为大模型研究要回答『scale 改变了什么本质假设』才有价值」                            |
| 「这个方法不够创新」           | 「这个方法的 insight 是『换参数涨点』而非『发现新的机制关系』」                          |
| 用通用 reviewer 话术冒充该学者 | 每条批评标注具体依据（taste / negative preference / evidence preference） |

***

## 致谢

本项目脱胎于对优秀学者学术判断标准的系统性研究。

***

## 注意事项

- **材料质量决定还原度**：学者的长文（论文、设计文档、审稿意见）> 访谈 > 社交媒体
- **合作作品的品位信号存在混叠**：需要特别标注共同作者的贡献边界
- **品位会演化**：分析时需要区分早期品位、当前品位和不变的底层标准
- **本项目用于学术训练与研究辅助**，不用于骚扰、隐私侵犯或不当用途

***

<div align="center">

**MIT License** © contributors

<sub>Made with 🎓 for everyone who wants to understand how great researchers judge what's worth doing.</sub>

</div>
