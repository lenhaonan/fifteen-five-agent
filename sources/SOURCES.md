# Agent 资料库索引

## 1. 广东省十五五规划纲要

- 文件：`sources/guangdong_15th_five_year_plan.pdf`
- 原始来源：用户提供的《广东省国民经济和社会发展第十五个五年规划纲要》扫描版 PDF
- 标题：《广东省国民经济和社会发展第十五个五年规划纲要》
- 审查批准：2026年1月29日省十四届人大五次会议审查批准
- 发布年月：2026年3月
- 页数：177页
- 文件类型：扫描版 PDF
- 当前状态：原件已纳入 agent；前5页普通文本提取字符数为0，全文 OCR 尚未完成。
- 检测元数据：`sources/guangdong_15th_five_year_plan.extraction_meta.json`

## 已人工读取并整理进知识库的内容

已整理到：

- `data/guangdong_15th_policy_frame.json`

重点覆盖：

- 目录结构
- 粤港澳大湾区建设
- 现代化产业体系
- 传统产业优化升级
- 新兴产业、未来产业
- 产业基础高级化、产业链现代化
- 科技自立自强
- 人工智能与数字广东
- 新型基础设施
- 新型能源体系
- 绿色低碳能源消费
- 海洋强省
- 广东考研专业方向映射

## 对考研专业选择的当前用途

该资料已用于建立广东十五五考研方向判断框架，重点支持：

- `085800 能源动力`
- `085500 机械`
- `085400 电子信息/控制工程`
- 储能、电池热管理、新能源装备、智能制造、过程装备数字化、能源系统控制等方向判断。

## 局限

目前没有完成 177 页逐页 OCR。也就是说：

- agent 已保存完整 PDF 原件；
- agent 已有重点章节知识库；
- 但尚不能对 PDF 全文进行关键词检索和逐段引用。

本机已检测到 Tesseract OCR 5.5，且已有中文简体语言包 `chi_sim`。已完成全文 OCR：

- OCR Markdown：`sources/guangdong_15th_five_year_plan.ocr.md`
- OCR 元数据：`sources/guangdong_15th_five_year_plan.ocr_meta.json`
- 搜索优化文本：`sources/guangdong_15th_five_year_plan.ocr.search.txt`

重新运行全文 OCR：

```powershell
python .\tools\ocr_pdf_tesseract.py --output .\sources\guangdong_15th_five_year_plan.ocr.md
```

如果中文搜索命中率低，运行：

```powershell
python .\tools\normalize_ocr_text.py
```

## 使用建议

当前 agent 可以稳定使用这份资料做“方向判断”和“规划框架生成”，例如：

- 能源动力是否贴合广东十五五。
- 机械、能源动力、控制工程如何排序。
- 某个项目或专业方向是否匹配新型能源体系、现代化产业体系、人工智能与数字广东。

但如果问题要求“全文所有出现次数”“逐页引用”“找某个词在第几页”，必须先完成 OCR。
