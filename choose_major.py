#!/usr/bin/env python3
"""Choose a kaoyan major for the user's Guangdong 15th Five-Year Plan context."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROFILE = BASE_DIR / "data" / "student_profile.json"
DEFAULT_MAJOR_RULES = BASE_DIR / "data" / "major_rules.json"
DEFAULT_POLICY = BASE_DIR / "data" / "guangdong_15th_policy_frame.json"
DEFAULT_SCHOOLS = BASE_DIR / "data" / "school_targets_guangdong.json"
DEFAULT_SOURCES = BASE_DIR / "data" / "research_sources.json"
DEFAULT_OUTPUT = BASE_DIR / "outputs" / "major_choice_report.md"


@dataclass(frozen=True)
class MajorScore:
    code: str
    name: str
    category: str
    score: float
    policy_fit: int
    undergraduate_fit: int
    salary_potential: int
    exam_feasibility: int
    risk_control: int
    tracks: list[str]
    avoid_tracks: list[str]
    reason: str
    matched_policy: list[str]


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def text(value: Any, fallback: str = "") -> str:
    if value is None:
        return fallback
    return str(value).strip() or fallback


def score_policy_fit(major: dict[str, Any], policy: dict[str, Any]) -> tuple[int, list[str]]:
    major_tags = {text(x) for x in as_list(major.get("policy_tags")) if text(x)}
    policy_themes = {text(x.get("name")) for x in as_list(policy.get("policy_themes")) if isinstance(x, dict)}
    matched = sorted(tag for tag in major_tags if tag in policy_themes)
    return min(5, 2 + len(matched)), matched


def score_majors(profile: dict[str, Any], rules: dict[str, Any], policy: dict[str, Any]) -> list[MajorScore]:
    weights = rules.get("scoring_weights", {})
    salary_bias = 1 if "工资" in text(profile.get("career_priority")) else 0
    math_penalty = 1 if text(profile.get("math_level")) in {"一般", "较弱", "弱"} else 0

    results: list[MajorScore] = []
    for major in as_list(rules.get("majors")):
        if not isinstance(major, dict):
            continue
        policy_fit, matched_policy = score_policy_fit(major, policy)
        undergraduate_fit = int(major.get("undergraduate_fit", 3))
        salary_potential = min(5, int(major.get("salary_potential", 3)) + salary_bias)
        exam_feasibility = max(1, int(major.get("exam_feasibility", 3)) - (math_penalty if "电子信息" in text(major.get("name")) else 0))
        risk_control = int(major.get("risk_control", 3))

        score = (
            policy_fit * float(weights.get("policy_fit", 0.25))
            + undergraduate_fit * float(weights.get("undergraduate_fit", 0.25))
            + salary_potential * float(weights.get("salary_potential", 0.25))
            + exam_feasibility * float(weights.get("exam_feasibility", 0.15))
            + risk_control * float(weights.get("risk_control", 0.10))
        )
        results.append(
            MajorScore(
                code=text(major.get("code")),
                name=text(major.get("name")),
                category=text(major.get("category")),
                score=round(score, 2),
                policy_fit=policy_fit,
                undergraduate_fit=undergraduate_fit,
                salary_potential=salary_potential,
                exam_feasibility=exam_feasibility,
                risk_control=risk_control,
                tracks=[text(x) for x in as_list(major.get("recommended_tracks")) if text(x)],
                avoid_tracks=[text(x) for x in as_list(major.get("avoid_tracks")) if text(x)],
                reason=text(major.get("reason")),
                matched_policy=matched_policy,
            )
        )
    return sorted(results, key=lambda item: item.score, reverse=True)


def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(text(cell, "-").replace("\n", "<br>") for cell in row) + " |")
    return "\n".join(lines)


def render_report(
    profile: dict[str, Any],
    scores: list[MajorScore],
    rules: dict[str, Any],
    schools: dict[str, Any],
    sources: dict[str, Any],
) -> str:
    rows = [
        [
            idx,
            f"{item.code} {item.name}",
            item.category,
            item.score,
            "、".join(item.matched_policy),
            "、".join(item.tracks[:5]),
        ]
        for idx, item in enumerate(scores, start=1)
    ]

    lines: list[str] = []
    lines.append("# 广东十五五背景下的考研专业选择报告")
    lines.append("")
    lines.append("## 一、个人画像")
    lines.append("")
    lines.append(md_table(["项目", "内容"], [
        ["本科专业", profile.get("undergraduate_major")],
        ["目标地区", profile.get("target_region")],
        ["数学水平", profile.get("math_level")],
        ["职业优先级", profile.get("career_priority")],
        ["默认策略", profile.get("preferred_exam_style")],
    ]))
    lines.append("")
    lines.append("## 二、专业排序")
    lines.append("")
    lines.append(md_table(["排序", "专业", "定位", "综合分", "政策匹配", "推荐方向"], rows))
    lines.append("")

    lines.append("## 三、结论")
    lines.append("")
    top = scores[0] if scores else None
    if top:
        lines.append(f"建议主线选择 **{top.code} {top.name}**。")
        lines.append("")
        lines.append(top.reason)
        lines.append("")
    lines.append("对当前画像来说，最稳的路径不是硬跨纯计算机或通用人工智能，而是沿着“过程装备基础 -> 能源/装备/控制 -> 新能源和智能化场景”推进。")
    lines.append("")

    lines.append("## 四、各专业细化判断")
    lines.append("")
    for item in scores:
        lines.append(f"### {item.code} {item.name}")
        lines.append("")
        lines.append(md_table(["维度", "评分"], [
            ["政策匹配", item.policy_fit],
            ["本科延续", item.undergraduate_fit],
            ["薪资潜力", item.salary_potential],
            ["考试可行性", item.exam_feasibility],
            ["风险控制", item.risk_control],
        ]))
        lines.append("")
        lines.append(f"推荐方向：{'、'.join(item.tracks)}。")
        lines.append("")
        lines.append(f"应避开：{'、'.join(item.avoid_tracks)}。")
        lines.append("")
        lines.append(item.reason)
        lines.append("")

    lines.append("## 五、广东学校梯队")
    lines.append("")
    for tier in as_list(schools.get("tiers")):
        if not isinstance(tier, dict):
            continue
        lines.append(f"### {text(tier.get('tier'))}")
        lines.append("")
        school_rows = []
        for school in as_list(tier.get("schools")):
            if isinstance(school, dict):
                school_rows.append([school.get("name"), "、".join(as_list(school.get("fit"))), school.get("why")])
        lines.append(md_table(["学校", "适配方向", "理由"], school_rows))
        lines.append("")

    lines.append("## 六、执行规则")
    lines.append("")
    for rule in as_list(rules.get("decision_rules")):
        lines.append(f"- {text(rule)}")
    lines.append("")

    lines.append("## 七、官方核对入口")
    lines.append("")
    source_rows = []
    for source in as_list(sources.get("sources")):
        if isinstance(source, dict):
            source_rows.append([source.get("title"), source.get("url"), source.get("notes")])
    lines.append(md_table(["来源", "链接/路径", "用途"], source_rows))
    lines.append("")
    lines.append("正式报名前必须重新核对当年招生目录、考试科目、招生人数、复试科目、导师方向和近三年录取分数。本报告用于初筛，不替代官方目录。")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a Guangdong kaoyan major choice report.")
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--rules", type=Path, default=DEFAULT_MAJOR_RULES)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--schools", type=Path, default=DEFAULT_SCHOOLS)
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--print", action="store_true")
    args = parser.parse_args()

    profile = load_json(args.profile)
    rules = load_json(args.rules)
    policy = load_json(args.policy)
    schools = load_json(args.schools)
    sources = load_json(args.sources)

    scores = score_majors(profile, rules, policy)
    report = render_report(profile, scores, rules, schools, sources)

    if args.print:
        print(report)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
        print(f"已生成：{args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
