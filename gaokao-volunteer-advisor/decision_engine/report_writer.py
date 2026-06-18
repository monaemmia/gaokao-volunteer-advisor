"""Minimal Markdown report writer for generated volunteer plans."""

from __future__ import annotations

import argparse
from typing import Any

from .common import load_data


def _line(text: Any) -> str:
    return "" if text is None else str(text).replace("\n", " ").strip()


def render_markdown(plan: dict[str, Any]) -> str:
    candidate = plan.get("candidate_summary") or {}
    lines = [
        "# 高考志愿方案样例报告",
        "",
        "## 考生概况",
        "",
        f"- 省份：{_line(candidate.get('province'))}",
        f"- 年份：{_line(candidate.get('year'))}",
        f"- 科类：{_line(candidate.get('subject_category'))}",
        f"- 分数/位次：{_line(candidate.get('score'))} / {_line(candidate.get('rank'))}",
        f"- 目标批次：{_line(candidate.get('target_batch'))}",
        "",
        "## 关键风险提示",
        "",
    ]
    warnings = plan.get("key_risk_warnings") or ["无额外风险提示。"]
    lines.extend(f"- {_line(item)}" for item in warnings)
    lines.extend(["", "## 方案明细", ""])

    for option in plan.get("plans") or []:
        lines.extend(
            [
                f"### {option.get('plan_name', '')}",
                "",
                _line(option.get("strategy_description")),
                "",
                "| 顺序 | 层次 | 学校 | 招生单元 | 录取风险 | 调剂风险 | 推荐理由 | 风险提示 |",
                "|---:|---|---|---|---|---|---|---|",
            ]
        )
        for item in option.get("volunteers") or []:
            lines.append(
                "| {order} | {category} | {school} | {unit} | {admission} | {adjustment} | {reason} | {warning} |".format(
                    order=item.get("order"),
                    category=_line(item.get("category")),
                    school=_line(item.get("university_name")),
                    unit=_line(item.get("major_or_group") or item.get("admission_unit")),
                    admission=_line(item.get("admission_risk")),
                    adjustment=_line(item.get("adjustment_risk")),
                    reason=_line(item.get("recommendation_reason")),
                    warning=_line(item.get("risk_warning")),
                )
            )
        if option.get("overall_warning"):
            lines.extend(["", "方案提示："])
            lines.extend(f"- {_line(item)}" for item in option["overall_warning"])
        lines.append("")

    lines.extend(["## 排除或限制项", ""])
    excluded = plan.get("excluded_units") or []
    if not excluded:
        lines.append("无排除或限制项。")
    else:
        lines.extend(
            [
                "| 学校 | 招生单元 | 处理 | 原因 |",
                "|---|---|---|---|",
            ]
        )
        for item in excluded:
            lines.append(
                f"| {_line(item.get('university_name'))} | {_line(item.get('major_or_group'))} | {_line(item.get('action'))} | {_line(item.get('reason'))} |"
            )

    lines.extend(["", "## 终审清单", ""])
    lines.extend(f"- {_line(item)}" for item in plan.get("final_review_checklist") or [])
    lines.extend(["", "说明：本报告由结构化样例数据生成，不构成录取承诺。正式使用必须替换为当年官方资料。", ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a generated volunteer plan to Markdown.")
    parser.add_argument("--plan", required=True, help="Volunteer plan JSON path.")
    parser.add_argument("--output", required=True, help="Markdown output path.")
    args = parser.parse_args()
    text = render_markdown(load_data(args.plan))
    from pathlib import Path

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
