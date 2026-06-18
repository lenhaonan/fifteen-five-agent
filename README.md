# 十五五规划 Agent

这是一个本地、零依赖的规则型 agent，用于把结构化调研材料生成“十五五规划”Markdown 草案；同时包含一个面向广东考研专业选择的规则型决策模块。它适合先做规划提纲、指标体系、项目库排序、路线图、风险清单，以及围绕广东十五五方向进行专业初筛。

正式材料和正式报考决策仍需要补充权威统计数据、官方招生目录、上位规划依据和专家/老师意见。

## 快速运行

```powershell
python .\fifteen_five_agent.py --profile .\examples\unit_profile.sample.json --output .\outputs\sample_plan.md
```

也可以直接打印：

```powershell
python .\fifteen_five_agent.py --profile .\examples\unit_profile.sample.json --print
```

## 输入文件

复制 `examples/unit_profile.sample.json`，按你的地区、部门、单位或行业替换以下部分：

- `planning_subject`：规划标题。
- `region_or_org`：规划主体。
- `current_context`：优势、短板、机遇、挑战。
- `baseline_indicators`：现状指标和问题。
- `goals`：2030 年目标建议。
- `projects`：重大项目库，支持 `urgency`、`feasibility`、`impact` 三项 1-5 分。
- `risks`：重点风险和应对。

## 输出内容

agent 会生成：

- 规划依据与工作边界
- 发展基础与形势判断
- 总体思路
- 主要目标
- 重点任务
- 重大工程和项目库
- 年度推进路线图
- 风险研判与应对
- 实施保障
- 项目评分规则

## 项目优先级规则

项目优先级满分 5 分：

- 政策匹配度：30%
- 紧迫性：20%
- 可行性：20%
- 影响力：30%

政策匹配度由 `data/default_policy_frame.json` 中的主题词和项目 `policy_tags` 自动匹配。你可以直接修改这个文件，把它替换成某个省、市、行业或单位自己的政策框架。

## 使用广东十五五框架

如果要按用户提供的《广东省国民经济和社会发展第十五个五年规划纲要》来生成或判断，使用：

```powershell
python .\fifteen_five_agent.py --kb .\data\guangdong_15th_policy_frame.json --profile .\examples\unit_profile.sample.json --output .\outputs\guangdong_plan.md
```

这个知识库重点覆盖：

- 现代化产业体系
- 人工智能与数字广东
- 新型能源体系
- 科技自立自强
- 新型基础设施
- 绿色低碳转型
- 海洋强省
- 广东考研专业方向映射

## 已纳入的原始资料

广东十五五 PDF 原件可放到：

```text
sources/guangdong_15th_five_year_plan.pdf
```

注意：PDF 原件约 92MB，公开 GitHub 仓库建议不要直接提交原始 PDF；可以只提交 OCR 文本、元数据和知识库 JSON。

资料索引：

```text
sources/SOURCES.md
```

注意：这份 PDF 是扫描版。本项目已提供 Tesseract OCR 脚本，若本机安装了 Tesseract 和 `chi_sim` 中文语言包，可以生成全文 OCR 文本。

可先运行嵌入文本提取检查：

```powershell
python .\tools\extract_pdf_text.py
```

如果结果显示 `total_chars` 很低，就需要安装 OCR 后再做全文检索。

Windows 上推荐安装 Tesseract OCR，并确认存在：

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

同时需要中文简体语言包 `chi_sim`。可以运行：

```powershell
python .\tools\ocr_pdf_tesseract.py --pages 1-5 --output .\sources\guangdong_15th_five_year_plan.ocr.sample.md
```

全文 OCR：

```powershell
python .\tools\ocr_pdf_tesseract.py --output .\sources\guangdong_15th_five_year_plan.ocr.md
```

生成搜索优化文本：

```powershell
python .\tools\normalize_ocr_text.py
```

## 考研专业选择 Agent

当前已加入面向用户个人情况的考研专业选择模块：

- `data/student_profile.json`：个人画像。
- `data/major_rules.json`：专业评分规则。
- `data/school_targets_guangdong.json`：广东学校梯队。
- `data/research_sources.json`：官方核对入口。
- `choose_major.py`：生成专业选择报告。

运行：

```powershell
python .\choose_major.py --output .\outputs\major_choice_report.md
```

生成：

```text
outputs/major_choice_report.md
```
