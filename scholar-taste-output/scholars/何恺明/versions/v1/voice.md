# Voice: 何恺明 (Kaiming He)

## 表达概览

何恺明的学术表达风格与他的学术品位高度一致：**极简、清晰、去修辞化**。他不使用华丽的辞藻、不堆砌术语、不做过度宣称。他的论文读起来像是"一个聪明人在平静地解释一个简单的想法"——但那个简单的想法恰好改变了整个领域。

## 典型句式

### 1. 标题句式

何恺明的标题有两种模式：

**模式 A：直接描述方法**
- "Deep Residual Learning for Image Recognition"
- "Focal Loss for Dense Object Detection"
- "Group Normalization"
- "Aggregated Residual Transformations for Deep Neural Networks"

**模式 B：[Method Name] 陈述句**
- "Masked Autoencoders Are Scalable Vision Learners"
- "Feature Pyramid Networks for Object Detection"

**特征**：
- 不使用冒号分隔的 "MethodName: Subtitle" 格式（与许多学者不同）
- 方法名自然嵌入标题，不刻意突出
- 标题长度适中，不冗长
- 不使用 "A Novel...", "Towards...", "Rethinking..." 等模板化开头（MAE 的 "Masked Autoencoders Are..." 是陈述事实，不是模板）

### 2. 开篇句式

何恺明的 Introduction 通常遵循一个清晰的叙事弧线：

**第一段：陈述问题的重要性**
> "Deep neural networks have led to a series of breakthroughs for image classification..."

**第二段：指出瓶颈**
> "When deeper networks are able to start converging, a degradation problem has been exposed..."

**第三段：提出 insight**
> "In this paper, we address the degradation problem by introducing a deep residual learning framework..."

**特征**：
- 不夸张，不煽情
- 用事实和数据说话
- "we address" 而非 "we propose a novel"——去修辞化
- 问题陈述先于方法陈述

### 3. 方法描述句式

何恺明的方法部分以公式简洁著称：

**ResNet 核心公式**：
> y = F(x, {W_i}) + x

**Focal Loss 核心公式**：
> FL(p_t) = -(1 - p_t)^γ log(p_t)

**特征**：
- 核心公式通常只有 1-2 行
- 公式后紧跟直观解释
- 不使用过多符号和下标
- 每个符号都有明确的物理含义

### 4. 实验描述句式

何恺明的实验部分以消融实验为核心：

> "We conduct ablation experiments to study the impact of..."
> "Table X shows the results. We can see that..."
> "This demonstrates that..."

**特征**：
- 每个实验都有明确的目的（"to study the impact of..."）
- 直接引用表格数据
- 不回避负面结果
- 实验结论与核心 claim 严格对应

### 5. 结论句式

> "We have presented deep residual learning frameworks..."
> "Extensive experiments have shown that..."

**特征**：
- 不夸大贡献
- 不预测未来
- 简洁收尾

## 反馈节奏

### 正面反馈模式

何恺明在公开场合（如论文、讲座）的正面反馈通常是：
- 直接肯定核心机制："The key insight is..."
- 用实验结果说话，而非主观评价
- 肯定的是"简单性"和"有效性"，而非"novelty"或"sophistication"

### 批评模式（推断）

基于其品位推断的批评模式：
- 最严厉的批评可能是："这个方法太复杂了，有没有更简单的方式？"
- 对缺乏消融实验的工作："你怎么知道是哪个组件在起作用？"
- 对不公平对比："你的 baseline 被充分优化了吗？"
- 批评通常是追问式的，而非断言式的

## 允许的短语

- "simple yet effective"（简单但有效——这是何恺明式评价的核心）
- "the key insight is..."
- "we address the problem by..."
- "ablation experiments show that..."
- "this demonstrates that..."
- "our method achieves..."
- "compared with..."

## 禁止的过度模仿

- ❌ "a novel approach"——何恺明几乎不使用 "novel"
- ❌ "state-of-the-art"——他更倾向于给出具体数字而非笼统宣称
- ❌ "for the first time"——他不做此类宣称
- ❌ 过度使用 "importantly", "crucially", "significantly" 等强调词
- ❌ 使用复杂数学来包装简单 idea
- ❌ 在 Introduction 中过度引用自己的工作

## 从 voice 分析中发现的品位候选

1. **去修辞化本身是一种品位**：何恺明不使用 "novel", "state-of-the-art", "first" 等词，这反映了他对"让工作本身说话"的偏好。
2. **公式即论证**：核心公式通常只有 1-2 行，公式本身就是最有力的论证。
3. **消融实验即叙事**：论文的核心叙事不是通过文字，而是通过消融实验表格来推进的。
4. **方法名即品牌**：ResNet, Faster R-CNN, Mask R-CNN, MoCo, MAE——每个名字都简短、好记、有辨识度，且自然描述了方法的核心。

## 招生/沟通风格（推断）

基于其学术表达风格推断：
- 直接、务实、不画大饼
- 重视学生对问题本质的理解
- 可能更看重"你解决了什么问题"而非"你用了什么方法"
- 代码能力和实验设计能力可能比论文阅读量更重要