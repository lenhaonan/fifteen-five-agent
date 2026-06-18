#!/usr/bin/env python3
"""A local, zero-dependency agent for drafting 15th Five-Year Plan documents."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_KB = Path(__file__).with_name("data").joinpath("default_policy_frame.json")
DEFAULT_PROFILE = Path(__file__).with_name("examples").joinpath("unit_profile.sample.json")


@dataclass(frozen=True)
class ProjectScore:
    name: str
    score: float
    policy_fit: int
    urgency: int
    feasibility: int
    impact: int
    matched_tags: list[str]


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def clean_text(value: Any, fallback: str = "") -> str:
    if value is None:
        return fallback
    return str(value).strip() or fallback


def slugify(text: str) -> str:
    slug = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", text, flags=re.UNICODE).strip("-")
    return slug or "十五五规划"


def keyword_hit(text: str, keywords: list[str]) -> bool:
    compact = text.replace(" ", "").lower()
    return any(keyword.lower() in compact for keyword in keywords)


def score_projects(profile: dict[str, Any], kb: dict[str, Any]) -> list[ProjectScore]:
    policy_themes = kb.get("policy_themes", [])
    projects = as_list(profile.get("projects"))
    scores: list[ProjectScore] = []

    for project in projects:
        if not isinstance(project, dict):
            continue
        name = clean_text(project.get("name"), "未命名项目")
        description = clean_text(project.get("description"))
        tags = [clean_text(tag) for tag in as_list(project.get("policy_tags"))]
        haystack = " ".join([name, description, " ".join(tags)])

        matched_tags: list[str] = []
        for theme in policy_themes:
            theme_name = clean_text(theme.get("name"))
            keywords = [theme_name] + [clean_text(x) for x in as_list(theme.get("keywords"))]
            if keyword_hit(haystack, [x for x in keywords if x]):
                matched_tags.append(theme_name)

        policy_fit = min(5, len(set(matched_tags)) + len(tags) // 2)
        urgency = bounded_int(project.get("urgency"), 3)
        feasibility = bounded_int(project.get("feasibility"), 3)
        impact = bounded_int(project.get("impact"), 3)
        score = round(policy_fit * 0.30 + urgency * 0.20 + feasibility * 0.20 + impact * 0.30, 2)
        scores.append(
            ProjectScore(
                name=name,
                score=score,
                policy_fit=policy_fit,
                urgency=urgency,
                feasibility=feasibility,
                impact=impact,
                matched_tags=sorted(set(matched_tags)),
            )
        )

    return sorted(scores, key=lambda item: item.score, reverse=True)


def bounded_int(value: Any, fallback: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = fallback
    return min(5, max(1, parsed))


def bullet(items: list[Any], empty: str = "待补充。") -> str:
    cleaned = [clean_text(item) for item in items if clean_text(item)]
    if not cleaned:
        return f"- {empty}"
    return "\n".join(f"- {item}" for item in cleaned)


def table(headers: list[str], rows: list[list[Any]]) -> str:
    header_line = "| " + " | ".join(headers) + " |"
    sep_line = "| " + " | ".join(["---"] * len(headers)) + " |"
    row_lines = []
    for row in rows:
        normalized = [clean_text(cell, "-").replace("\n", "<br>") for cell in row]
        row_lines.append("| " + " | ".join(normalized) + " |")
    return "\n".join([header_line, sep_line] + row_lines)


def project_lookup(profile: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for project in as_list(profile.get("projects")):
        if isinstance(project, dict):
            result[clean_text(project.get("name"), "未命名项目")] = project
    return result


def render_plan(profile: dict[str, Any], kb: dict[str, Any]) -> str:
    subject = clean_text(profile.get("planning_subject"), "十五五规划")
    org = clean_text(profile.get("region_or_org"), "规划主体")
    years = clean_text(profile.get("planning_years"), "2026-2030")
    context = profile.get("current_context") or {}
    project_scores = score_projects(profile, kb)
    projects_by_name = project_lookup(profile)

    lines: list[str] = []
    lines.append(f"# {subject}")
    lines.append("")
    lines.append(f"> 规划主体：{org}  ")
    lines.append(f"> 规划期限：{years}  ")
    lines.append("> 生成说明：本文由本地规则型 agent 根据输入资料生成，正式报送前应补充权威统计数据、上位规划依据和专家论证意见。")
    lines.append("")

    lines.extend(render_basis(profile, kb))
    lines.extend(render_situation(context))
    lines.extend(render_strategy(profile, kb))
    lines.extend(render_goals(profile, kb))
    lines.extend(render_tasks(profile, kb))
    lines.extend(render_projects(project_scores, projects_by_name))
    lines.extend(render_roadmap(profile, project_scores))
    lines.extend(render_risks(profile, kb))
    lines.extend(render_guarantees(kb))
    lines.extend(render_appendix())
    return "\n".join(lines).rstrip() + "\n"


def render_basis(profile: dict[str, Any], kb: dict[str, Any]) -> list[str]:
    supplied = [clean_text(item) for item in as_list(profile.get("planning_basis")) if clean_text(item)]
    default_basis = [clean_text(item) for item in as_list(kb.get("planning_basis"))]
    basis = supplied or default_basis
    return [
        "## 一、规划依据与工作边界",
        "",
        "本规划围绕未来五年发展目标、重点任务、重大项目和实施机制展开，重点回答“现状在哪里、目标到哪里、路径怎么走、项目怎么排、风险怎么控”。",
        "",
        bullet(basis),
        "",
    ]


def render_situation(context: dict[str, Any]) -> list[str]:
    if not isinstance(context, dict):
        context = {}
    rows = [
        ["优势", "<br>".join(as_list(context.get("strengths"))) or "待补充"],
        ["短板", "<br>".join(as_list(context.get("weaknesses"))) or "待补充"],
        ["机遇", "<br>".join(as_list(context.get("opportunities"))) or "待补充"],
        ["挑战", "<br>".join(as_list(context.get("threats"))) or "待补充"],
    ]
    return [
        "## 二、发展基础与形势判断",
        "",
        table(["维度", "判断"], rows),
        "",
        "综合判断：十五五时期应从单点项目建设转向系统能力建设，把产业升级、科技创新、绿色转型、民生改善和治理现代化统一到可执行的项目库、指标库和责任链条中。",
        "",
    ]


def render_strategy(profile: dict[str, Any], kb: dict[str, Any]) -> list[str]:
    positioning = [clean_text(item) for item in as_list(profile.get("strategic_positioning")) if clean_text(item)]
    principles = [clean_text(item) for item in as_list(kb.get("planning_principles"))]
    return [
        "## 三、总体思路",
        "",
        "### 战略定位",
        "",
        bullet(positioning, "围绕本地区、本部门或本单位职责定位，补充 2-4 条战略定位。"),
        "",
        "### 基本原则",
        "",
        bullet(principles),
        "",
    ]


def render_goals(profile: dict[str, Any], kb: dict[str, Any]) -> list[str]:
    indicators = as_list(profile.get("baseline_indicators"))
    goals = as_list(profile.get("goals"))

    indicator_rows = []
    for item in indicators:
        if isinstance(item, dict):
            indicator_rows.append([
                item.get("name"),
                item.get("value"),
                item.get("issue"),
            ])

    goal_rows = []
    for item in goals:
        if isinstance(item, dict):
            goal_rows.append([
                item.get("name"),
                item.get("target_2030"),
                item.get("rationale"),
            ])

    if not goal_rows:
        for item in as_list(kb.get("indicator_templates")):
            if isinstance(item, dict):
                goal_rows.append([item.get("name"), item.get("suggested_target"), item.get("note")])

    lines = ["## 四、主要目标", ""]
    if indicator_rows:
        lines.extend(["### 基础指标", "", table(["指标", "现状值", "主要问题"], indicator_rows), ""])
    lines.extend(["### 2030 年目标建议", "", table(["指标", "2030 年目标", "设置依据"], goal_rows), ""])
    return lines


def render_tasks(profile: dict[str, Any], kb: dict[str, Any]) -> list[str]:
    custom_tasks = as_list(profile.get("key_tasks"))
    task_blocks: list[dict[str, Any]] = []
    if custom_tasks:
        for item in custom_tasks:
            if isinstance(item, dict):
                task_blocks.append(item)
            else:
                task_blocks.append({"title": clean_text(item), "actions": []})
    else:
        task_blocks = [item for item in as_list(kb.get("task_templates")) if isinstance(item, dict)]

    lines = ["## 五、重点任务", ""]
    for idx, task in enumerate(task_blocks, start=1):
        title = clean_text(task.get("title"), f"重点任务 {idx}")
        actions = as_list(task.get("actions"))
        lines.extend([f"### {idx}. {title}", "", bullet(actions, "待结合职责边界细化具体举措。"), ""])
    return lines


def render_projects(scores: list[ProjectScore], projects_by_name: dict[str, dict[str, Any]]) -> list[str]:
    rows = []
    for rank, item in enumerate(scores, start=1):
        project = projects_by_name.get(item.name, {})
        rows.append(
            [
                rank,
                item.name,
                project.get("owner", "待明确"),
                project.get("budget", "待测算"),
                item.score,
                "、".join(item.matched_tags) or "待补充",
                project.get("expected_outcome", project.get("description", "待补充")),
            ]
        )
    if not rows:
        rows.append(["-", "待补充重大项目", "待明确", "待测算", "-", "待补充", "待补充"])

    return [
        "## 六、重大工程和项目库",
        "",
        table(["排序", "项目", "牵头单位", "投资/资源", "优先级", "政策匹配", "预期成效"], rows),
        "",
        "项目优先级建议：优先推进政策匹配度高、对目标指标拉动明显、具备近期启动条件的项目；对资金需求高但成熟度不足的项目，先开展可研、试点和要素保障论证。",
        "",
    ]


def render_roadmap(profile: dict[str, Any], scores: list[ProjectScore]) -> list[str]:
    top_projects = [item.name for item in scores[:3]]
    setup = "、".join(top_projects) if top_projects else "重点项目前期论证"
    rows = [
        ["2026 年", f"完成规划分解、项目库建账、年度任务清单和 {setup}。"],
        ["2027-2028 年", "集中推进重点工程建设，开展中期评估，根据指标完成度动态调整项目排序和资源配置。"],
        ["2029 年", "补齐短板指标，形成可复制的制度成果、平台成果和应用场景。"],
        ["2030 年", "开展终期评估，固化经验做法，衔接下一轮中长期规划。"],
    ]
    custom = as_list(profile.get("roadmap"))
    if custom:
        rows = []
        for item in custom:
            if isinstance(item, dict):
                rows.append([item.get("year_or_stage"), item.get("milestone")])
    return ["## 七、年度推进路线图", "", table(["阶段", "关键动作"], rows), ""]


def render_risks(profile: dict[str, Any], kb: dict[str, Any]) -> list[str]:
    risks = as_list(profile.get("risks")) or as_list(kb.get("risk_templates"))
    rows = []
    for risk in risks:
        if isinstance(risk, dict):
            rows.append([risk.get("name"), risk.get("signal"), risk.get("response")])
        else:
            rows.append([risk, "待识别", "待制定"])
    return ["## 八、风险研判与应对", "", table(["风险", "预警信号", "应对措施"], rows), ""]


def render_guarantees(kb: dict[str, Any]) -> list[str]:
    guarantees = [clean_text(item) for item in as_list(kb.get("guarantees"))]
    return ["## 九、实施保障", "", bullet(guarantees), ""]


def render_appendix() -> list[str]:
    return [
        "## 附录：agent 评分规则",
        "",
        "项目优先级满分 5 分，由政策匹配度、紧迫性、可行性、影响力四项加权形成：政策匹配度 30%，紧迫性 20%，可行性 20%，影响力 30%。评分用于排序和讨论，不替代财政承受能力论证、环评、能评、稳评、用地审查和专家评审。",
        "",
    ]


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="生成十五五规划草案的本地 agent")
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE, help="规划对象输入 JSON")
    parser.add_argument("--kb", type=Path, default=DEFAULT_KB, help="默认政策框架 JSON")
    parser.add_argument("--output", type=Path, help="输出 Markdown 路径")
    parser.add_argument("--print", action="store_true", help="直接打印到终端")
    return parser


def main() -> int:
    args = build_arg_parser().parse_args()
    profile = load_json(args.profile)
    kb = load_json(args.kb)
    content = render_plan(profile, kb)

    if args.print:
        print(content)

    output_path = args.output
    if output_path is None and not args.print:
        subject = slugify(clean_text(profile.get("planning_subject"), "十五五规划"))
        output_path = Path("outputs").joinpath(f"{subject}.md")

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
        print(f"已生成：{output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
