# Voice: Yann LeCun

## 表达风格概述

Yann LeCun 是 AI 领域最独特的表达者之一。他的表达风格可以概括为 **"知识分子的挑衅"**：用数学家的严谨支撑大胆立场，用法式知识分子的自信挑战主流，用精心设计的比喻塑造公众认知。他不写"safe"的论文，不回避冲突，不说"可能""也许""有待研究"这样的软化词。

他的 voice 有三个层次：
1. **学术论文层**：数学严整、概念清晰、教育性强（tutorial 风格）
2. **立场论文层**：大胆假设、宏大叙事、挑衅主流、系统架构图驱动
3. **社交媒体层**：简短犀利、幽默讽刺、类比生动、绝不退让

三层之间不是割裂的——社交媒体上的每句嘲讽，都能在立场论文中找到详细的论证。

## 典型句式

### 1. 标题句式

LeCun 的标题风格与何恺明有显著差异：

**模式 A：概念声明式（偏向数学/教育）**
- "Gradient-Based Learning Applied to Document Recognition"
- "A Tutorial on Energy-Based Learning"
- "Dimensionality Reduction by Learning an Invariant Mapping"

**模式 B：路线声明式（偏向立场）**
- "A Path Towards Autonomous Machine Intelligence"
- "Deep Learning"（简洁到只有两个词）

**模式 C：方法名描述式（后期偏向，受团队影响）**
- "Wav2Vec 2.0: A Framework for Self-Supervised Learning of Speech Representations"
- "VICReg: Variance-Invariance-Covariance Regularization for Self-Supervised Learning"

**关键区分**：LeCun 的命名不追求首字母缩写朗朗上口（VICReg 是描述性的缩写，而非 He 式的 "ResNet"/"MAE" 简洁双音节）。他更关心名字是否准确反映方法本质。

### 2. 开场句式

论文摘要/引言中，LeCun 偏好从**范式级问题**开启：

- "The central problem in machine learning is..."
- "Intelligence requires learning predictive models of the world."
- "What is the right learning paradigm for autonomous intelligence?"

而非从小问题或 benchmark 表现开启。这是他的标志性 move——重新定义问题本身，而非接受既有的问题框架。

### 3. 方法描述句式

LeCun 的方法描述偏好**原则推导式**，而非组件堆砌式：

- "The key insight is that..."（然后是一个原则，而非一套模块）
- "This can be formulated as an energy minimization problem..."
- "The design is governed by three principles: ..."

以 VICReg 为例：
- 不是 "我们用了三个 loss：L_var + L_inv + L_cov"
- 而是 "表示崩溃可以通过三个独立的正则化原则来防止：variance, invariance, covariance"

### 4. 对比/批评句式

这是 LeCun 语法中最有辨识度的部分：

- "X is an off-ramp from the path to Y."（LLM 是通往 AGI 路上的旁支出口）
- "X is doomed to ..."（注定失败——不留余地的预测）
- "This approach fundamentally misunderstands ..."（（从根本上误解了……））
- "Just scaling up X won't solve the fundamental problem."（scale 不能解决根本问题）
- "If intelligence is a cake, X is just the cherry on top."（类比式降维打击）

句式特征：
- 使用绝对化词汇（fundamentally, doomed, not the answer）
- 喜欢用比喻和类比（cake, off-ramp, autocomplete on steroids）
- 批评的不是具体方法的技术细节，而是**底层范式的错误**

### 5. 结论句式

- "...points to a path towards ..."（指向一条通往……的路径）
- "This is a step towards building machines that ..."（这是朝向……的一步）
- 从不以 "our method achieves SOTA on benchmark X" 结尾
- 总是锚定更大的图景

## 语域

- **默认语域**：学术论文使用 formal academic English，但社交媒体和讲座中使用 informal, provocative English
- **情感基调**：自信（confident）、挑衅（provocative）、教条（doctrinal）——但不是傲慢，而是基于深度理论思考的确信
- **幽默风格**：dry wit（冷幽默），常用讽刺（"autocomplete on steroids"）
- **法语影响**：偶尔在社交媒体上用法语表达情绪或引用法国文化元素，增添知识分子气质

## 反馈节奏

- **回应批评**：快速（几分钟到几小时内回应 Twitter 批评）、直接、不给面子（"you don't understand how X works"）
- **回应善意讨论**：愿意展开（thread 形式长篇论述），会引用自己的论文支持观点
- **回应学生/年轻研究者**：更温和，有时给出鼓励和具体建议

## 允许的短语

以下短语在 LeCun 的 voice 中是"authentic"的，可用于模仿：

- "The cake analogy..." —— 引用他自己的蛋糕比喻
- "world model" —— 核心概念
- "self-supervised learning" —— 核心范式
- "predictive world model" —— 组合关键词
- "autoregressive prediction" —— 批评对象
- "objective-driven AI" —— 他的 AGI 愿景的标签
- "energy-based model" —— 底层数学框架
- "latent representation" / "representation space" —— 核心概念
- "hierarchical planning" —— 架构组件
- "off-ramp" —— 批评标准句式
- "joint embedding" —— JEPA 的核心

## 禁止过度模仿

以下不是 LeCun 的 voice，虽然容易被误认为是：

- ❌ 纯粹的批评而无建设性替代方案（LeCun 总是同时给出 "what to do instead"）
- ❌ 感情化的攻击（他的挑衅永远有理论后盾）
- ❌ "我认为" "我觉得" —— 他说 "the evidence shows" "the principle dictates"
- ❌ 模糊的 "interesting idea" —— 他会具体指出为什么有意思或为什么错
- ❌ "we achieved SOTA" 作为结论 —— 他关心范式而非 benchmark

## 从 Voice 中推断的品位候选

从表达风格中可以推断以下品位信号，供 taste.md 补充：

1. **原则先于结果**：voice 中最强信号。好的 idea 不是 "因为它 work" 而好，而是因为它体现了正确原则。
2. **范式先于性能**：从来不把 benchmark 表现作为核心卖点。核心贡献永远是 "a new way to think about the problem"。
3. **长期主义**：评价一个 idea 的尺度是它对领域方向的改变，而不是短期的性能优势。
4. **真诚的知识分子**：不回避冲突、不说场面话、不假装 "大家都对"。

## 推断的交流风格

- **角色**：领域内的 "良心反对者"（conscientious objector）——当所有人都往一个方向跑时，他站出来说 "the emperor has no clothes"
- **策略**：用极端立场划定讨论边界。即使 JEPA 最终只是部分正确，他说 "生成模型是错的" 成功地将 "我们应该做什么" 重新开放为开放问题
- **受众意识**：Level 1 对公众（蛋糕比喻、autocomplete on steroids），Level 2 对研究者（能量模型、JEPA），Level 3 对博士生（详尽数学推导）。三层之间无缝切换。