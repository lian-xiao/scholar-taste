# Generated Scholar Skill Schema

## 目录结构

```
scholars/{slug}/
  SKILL.md                  # 合并后的完整 skill 文件
  taste.md                  # 学术品位分析
  voice.md                  # 语言风格与说话方式
  critique_protocol.md      # 点评协议
  sources.jsonl             # 来源记录
  evidence_ledger.json      # 证据账本
  manifest.json             # 产物清单与质量状态
  meta.json                 # 元数据
  change_log.md             # 变更日志
  materials/                # 原始材料
  research/                 # 公开研究
    raw/                    # 原始研究笔记
    merged/                 # 合并后研究
    reviews/                # 审计结果
  versions/                 # 历史版本
```

## SKILL.md

YAML frontmatter 必须包含：
- `name`: `scholar-{slug}`
- `description`: 描述该学者的学术品位与表达方式
- `user-invocable`: `true`

正文包含三部分：
- PART A: Academic Taste（来自 taste.md）
- PART B: Voice（来自 voice.md）
- PART C: Critique Protocol（来自 critique_protocol.md）
- Operating Rules: 7 条固定规则

## taste.md

必须包含以下维度：
1. 总体判断（overall_judgment）
2. 代表作拆解（paper_breakdown）
3. 四维品位：
   - 问题偏好（problem_preference）
   - insight 偏好（insight_preference）
   - 证据偏好（evidence_preference）
   - 表达偏好（expression_preference）
4. 学术谱系（academic_lineage）
5. 品位演化（taste_evolution）
6. 负偏好（negative_preferences）
7. idea 评价问题链（evaluation_questions）
8. 可扮演判断协议（judgment_protocol）

每个核心结论必须能反查到 evidence_ledger.json 中的 claim_id。

## voice.md

必须包含：
1. 表达总览
2. 典型句式
3. 反馈节奏
4. 允许使用的短语
5. 禁止过度模仿

## critique_protocol.md

必须包含：
1. 输入分类（idea / proposal / paper draft / experiment plan / rebuttal / research direction choice）
2. 内部判断顺序（问题→insight→证据→表达→输出）
3. 输出结构（verdict / 核心问题 / 保留部分 / 必须改的部分 / 下一步 / 不确定性声明）

## sources.jsonl

每行一个 JSON 对象：
```json
{
  "source_id": "src_...",
  "type": "paper_metadata|official_page|interview|talk|blog|chat|meeting|quote|review|book|other",
  "title": "",
  "url": "",
  "local_path": "",
  "date": "",
  "source_rank": 1-7,
  "privacy": "public|local",
  "collected_at": "",
  "notes": "",
  "usable_for_claims": true|false
}
```

## evidence_ledger.json

```json
{
  "claims": {
    "claim_XXXX": {
      "claim_id": "claim_XXXX",
      "claim": "判断文本",
      "claim_type": "problem_preference|insight_preference|evidence_preference|expression_preference|voice|negative_preference",
      "support": [
        {
          "source_id": "work_XXXX",
          "source_type": "paper|book|chat|quote|meeting|review|email|lecture|interview|blog|other",
          "anchor": "title/abstract/summary",
          "paraphrase": "转述内容",
          "weight": 0.0-1.0
        }
      ],
      "counter_evidence": [],
      "confidence": "high|medium|low",
      "limitations": ""
    }
  },
  "metadata": {
    "created_at": "",
    "updated_at": "",
    "total_claims": 0
  }
}
```

## manifest.json

```json
{
  "schema_version": "1.0",
  "artifacts": {
    "combined_skill": "SKILL.md",
    "taste": "taste.md",
    "voice": "voice.md",
    "critique_protocol": "critique_protocol.md",
    "sources": "sources.jsonl",
    "evidence_ledger": "evidence_ledger.json"
  },
  "quality": {
    "source_grounding": "pass|warn|fail",
    "voice_grounding": "pass|warn|fail",
    "taste_specificity": "pass|warn|fail",
    "copyright_safety": "pass|warn|fail"
  }
}
```

## meta.json

```json
{
  "name": "",
  "display_name": "",
  "slug": "",
  "field": "",
  "institution": "",
  "language": "zh-CN|en",
  "research_mode": "web_only|local_first|local_only",
  "distill_depth": "quick|standard|deep",
  "created_at": "",
  "updated_at": "",
  "version": "v1",
  "material_sufficiency_score": 0,
  "source_counts": {},
  "thin_dimensions": [],
  "corrections_count": 0
}
```

## change_log.md

每次更新新增一节：
```markdown
## v1 -> v2 | YYYY-MM-DD

Update type: reinforce|refine|contradict|expand|voice_only|no_change

### Taste Changes
- ...

### Voice Changes
- ...

### Critique Protocol Changes
- ...

### Unchanged Core
- ...
```
