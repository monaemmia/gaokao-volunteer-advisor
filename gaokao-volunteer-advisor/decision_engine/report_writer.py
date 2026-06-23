"""Markdown report writer for generated volunteer plans."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from .common import list_from_payload, load_data


def _line(text: Any) -> str:
    return "" if text is None else str(text).replace("\n", " ").strip()


_STATUS_LABELS = {
    "consensus": "共识区（各方都不反对）",
    "candidate_leaning": "考生倾向",
    "parent_leaning": "父母/影响人倾向",
    "contested": "有争议（有人反对）",
}

_CONFIDENCE_LABELS = {
    "high": "高",
    "medium": "中",
    "low": "低",
    "unknown": "未知",
}


def _collect_unique_volunteers(plan: dict[str, Any]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for option in plan.get("plans") or []:
        for item in option.get("volunteers") or []:
            unit_id = item.get("unit_id")
            if unit_id and unit_id not in seen:
                seen.add(unit_id)
                result.append(item)
    return result


def _index_by_id(items: list[dict[str, Any]] | None, key: str) -> dict[str, dict[str, Any]]:
    return {
        str(item.get(key)): item
        for item in items or []
        if isinstance(item, dict) and item.get(key) is not None
    }


def _render_stakeholder_section(plan: dict[str, Any], lines: list[str]) -> None:
    alignment = plan.get("stakeholder_alignment")
    if not alignment:
        return
    analysis = alignment.get("conflict_analysis") or {}
    lines.extend(["", "## 家庭分歧与协商", "", _line(analysis.get("summary")), ""])

    conflicts = analysis.get("conflicts") or []
    if conflicts:
        lines.extend(["| 维度 | 程度 | 协商引导 |", "|---|---|---|"])
        sev_label = {"high": "高", "medium": "中", "low": "低"}
        dim_label = {"major": "专业", "city": "城市", "risk": "风险偏好", "priority": "优先级", "cost": "费用"}
        for conflict in conflicts:
            lines.append(
                "| {dim} | {sev} | {prompt} |".format(
                    dim=dim_label.get(conflict.get("dimension"), _line(conflict.get("dimension"))),
                    sev=sev_label.get(conflict.get("severity"), _line(conflict.get("severity"))),
                    prompt=_line(conflict.get("discussion_prompt")),
                )
            )
        lines.append("")

    group_map = [
        ("consensus", alignment.get("consensus_zone_unit_ids")),
        ("candidate_leaning", alignment.get("candidate_leaning_unit_ids")),
        ("parent_leaning", alignment.get("parent_leaning_unit_ids")),
        ("contested", alignment.get("contested_unit_ids")),
    ]
    for status, ids in group_map:
        if ids:
            lines.append(f"- **{_STATUS_LABELS[status]}**：{len(ids)} 个招生单元（{'、'.join(ids)}）")
    guidance = analysis.get("negotiation_guidance") or []
    if guidance:
        lines.extend(["", "协商建议："])
        lines.extend(f"- {_line(item)}" for item in guidance)


def _render_strategy_section(explanation_result: dict[str, Any] | None, lines: list[str]) -> None:
    if not explanation_result:
        return
    strategy_text = _line(explanation_result.get("strategy_explanation"))
    if not strategy_text:
        return
    lines.extend(["## 策略说明", "", strategy_text, ""])


def _render_plan_tables(plan: dict[str, Any], lines: list[str]) -> None:
    lines.extend(["## 方案明细", ""])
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
            lines.extend(f"- {_line(item)}" for item in option.get("overall_warning") or [])
        lines.append("")


def _render_excluded_units(plan: dict[str, Any], lines: list[str]) -> None:
    lines.extend(["## 排除或限制项", ""])
    excluded = plan.get("excluded_units") or []
    if not excluded:
        lines.append("无排除或限制项。")
        lines.append("")
        return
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
    lines.append("")


def _render_major_exit_section(explanation_result: dict[str, Any] | None, lines: list[str]) -> None:
    if not explanation_result:
        return
    unit_explanations = explanation_result.get("unit_explanations") or []
    if not unit_explanations:
        return
    lines.extend(["## 专业出口参考", ""])
    for item in unit_explanations[:8]:
        header = f"{_line(item.get('university_name'))} {_line(item.get('major_or_group'))}".strip()
        if not header:
            header = _line(item.get("unit_id"))
        lines.append(f"- **{header}**：{_line(item.get('recommendation_text'))}")
        risk_notes = _line(item.get("risk_notes"))
        if risk_notes:
            lines.append(f"  风险提示：{risk_notes}")
    lines.append("")


def _render_fallback_section(plan: dict[str, Any], lines: list[str]) -> None:
    fallback = plan.get("fallback_guidance") or {}
    if not fallback:
        return
    lines.extend(["## 征集志愿指引", ""])
    summary = _line(fallback.get("summary"))
    if summary:
        lines.append(summary)
        lines.append("")
    checklist = fallback.get("supplementary_checklist") or []
    lines.extend(f"- {_line(item)}" for item in checklist)
    lines.append("")


def _source_note(source_ids: list[str], source_map: dict[str, dict[str, Any]]) -> str:
    if not source_ids:
        return "未绑定来源"
    parts = []
    for source_id in source_ids[:3]:
        source = source_map.get(source_id)
        if source:
            parts.append(
                "{title}（{authority} / {status} / {date}）".format(
                    title=_line(source.get("source_title")) or source_id,
                    authority=_line(source.get("authority_level")) or "未知级别",
                    status=_line(source.get("source_status")) or "状态未知",
                    date=_line(source.get("publish_date")) or "日期未知",
                )
            )
        else:
            parts.append(source_id)
    if len(source_ids) > 3:
        parts.append(f"另有 {len(source_ids) - 3} 条来源")
    return "；".join(parts)


def _render_sources_section(
    plan: dict[str, Any],
    risk_results: list[dict[str, Any]] | None,
    source_documents: list[dict[str, Any]] | None,
    lines: list[str],
) -> None:
    risk_by_id = _index_by_id(risk_results, "unit_id")
    source_map = _index_by_id(source_documents, "source_id")
    volunteers = _collect_unique_volunteers(plan)
    if not volunteers:
        return
    lines.extend(["## 数据来源与置信度", ""])
    lines.extend(
        [
            "| 学校 | 招生单元 | 置信度 | 关键来源 |",
            "|---|---|---|---|",
        ]
    )
    for item in volunteers:
        risk = risk_by_id.get(str(item.get("unit_id")), {})
        confidence = _CONFIDENCE_LABELS.get(str(risk.get("confidence")), "未知")
        source_ids = list(risk.get("source_ids") or item.get("source_ids") or [])
        lines.append(
            "| {school} | {unit} | {confidence} | {sources} |".format(
                school=_line(item.get("university_name")),
                unit=_line(item.get("major_or_group") or item.get("admission_unit")),
                confidence=confidence,
                sources=_line(_source_note(source_ids, source_map)),
            )
        )
    lines.append("")

    low_confidence = [
        item for item in volunteers
        if str((risk_by_id.get(str(item.get("unit_id")), {}) or {}).get("confidence")) in {"low", "unknown"}
    ]
    if low_confidence:
        lines.append("低置信度提示：")
        for item in low_confidence:
            risk = risk_by_id.get(str(item.get("unit_id")), {}) or {}
            lines.append(
                "- {school} {unit}：录取风险估算置信度为 {confidence}，需在官方数据补齐后复核。".format(
                    school=_line(item.get("university_name")),
                    unit=_line(item.get("major_or_group") or item.get("admission_unit")),
                    confidence=_CONFIDENCE_LABELS.get(str(risk.get("confidence")), "未知"),
                )
            )
        lines.append("")


def _render_review_summary(final_review: dict[str, Any] | None, draft_mode: bool, lines: list[str]) -> None:
    if not final_review:
        if draft_mode:
            lines.extend(["## 终审状态", "", "当前为草稿模式，尚未绑定 `final_review_result`。", ""])
        return
    passed = bool(final_review.get("passed"))
    lines.extend(
        [
            "## 终审状态",
            "",
            f"- 审核结论：{'已通过' if passed else '未通过'}",
            f"- 阻断项：{len(final_review.get('blocking_issues') or [])}",
            f"- 高风险提示：{len(final_review.get('high_risk_issues') or [])}",
            f"- 数据缺口：{len(final_review.get('data_gaps') or [])}",
            f"- 人工复核项：{len(final_review.get('manual_review_items') or [])}",
            "",
        ]
    )
    for title, key in (
        ("阻断项", "blocking_issues"),
        ("高风险提示", "high_risk_issues"),
        ("数据缺口", "data_gaps"),
        ("人工复核项", "manual_review_items"),
    ):
        items = final_review.get(key) or []
        if items:
            lines.append(f"{title}：")
            lines.extend(f"- {_line(item)}" for item in items)
            lines.append("")


def _matches_any(text: str, patterns: list[str]) -> bool:
    return any(pattern in text for pattern in patterns)


def _checklist_status(
    checklist_item: str,
    final_review: dict[str, Any] | None,
    plan: dict[str, Any],
) -> tuple[str, str]:
    if not final_review:
        return "待终审", "缺少 final_review_result。"

    issue_texts = [
        _line(item)
        for key in ("blocking_issues", "high_risk_issues", "data_gaps", "manual_review_items")
        for item in (final_review.get(key) or [])
    ]
    fallback_ready = bool((plan.get("fallback_guidance") or {}).get("supplementary_checklist"))
    item = checklist_item

    if "征集志愿" in item:
        return ("通过", "已附征集志愿指引。") if fallback_ready else ("需处理", "缺少 fallback_guidance。")
    if "录取承诺" in item:
        related = [text for text in issue_texts if _matches_any(text, ["承诺", "保证录取", "一定录取", "100%"])]
    elif "保底" in item:
        related = [text for text in issue_texts if _matches_any(text, ["保底", "保层", "can_be_safety", "真实保底", "调剂风险"])]
    elif "调剂" in item:
        related = [text for text in issue_texts if "调剂" in text]
    elif "大小年" in item or "波动" in item or "位次" in item:
        related = [text for text in issue_texts if _matches_any(text, ["大小年", "波动", "位次", "volatile"])]
    else:
        related = [text for text in issue_texts if _matches_any(text, ["source", "官方", "招生", "章程", "schema", "数据"])]

    if related:
        return "需处理", related[0]
    return "通过", "终审未发现与此项直接相关的阻断或披露问题。"


def _render_checklist(plan: dict[str, Any], final_review: dict[str, Any] | None, lines: list[str]) -> None:
    lines.extend(["## 审核清单", ""])
    lines.extend(["| 检查项 | 状态 | 说明 |", "|---|---|---|"])
    for item in plan.get("final_review_checklist") or []:
        status, note = _checklist_status(_line(item), final_review, plan)
        lines.append(f"| {_line(item)} | {status} | {_line(note)} |")
    lines.append("")


def render_markdown(
    plan: dict[str, Any],
    *,
    final_review: dict[str, Any] | None = None,
    risk_results: list[dict[str, Any]] | None = None,
    explanation_result: dict[str, Any] | None = None,
    source_documents: list[dict[str, Any]] | None = None,
    draft_mode: bool = False,
) -> str:
    candidate = plan.get("candidate_summary") or {}
    title = "# 高考志愿方案草稿" if draft_mode else "# 高考志愿正式报告"
    lines = [
        title,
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
    lines.append("")

    _render_strategy_section(explanation_result, lines)
    _render_plan_tables(plan, lines)
    _render_excluded_units(plan, lines)
    _render_major_exit_section(explanation_result, lines)
    _render_fallback_section(plan, lines)
    _render_sources_section(plan, risk_results, source_documents, lines)
    _render_stakeholder_section(plan, lines)
    _render_review_summary(final_review, draft_mode, lines)
    _render_checklist(plan, final_review, lines)

    if draft_mode:
        lines.extend(["说明：本文件为终审前草稿，仅用于内部核查与 `final_reviewer` 复核，不得作为正式建议交付。", ""])
    else:
        lines.extend(["说明：本报告已通过当前结构化终审，但仍不构成录取承诺，正式填报前须核对当年官方资料。", ""])
    return "\n".join(lines)


def _load_optional_list(path: str | None, *keys: str) -> list[dict[str, Any]] | None:
    if not path:
        return None
    data = load_data(path)
    for key in keys:
        items = list_from_payload(data, key)
        if items:
            return items
    return None


def _load_optional_object(path: str | None, nested_key: str | None = None) -> dict[str, Any] | None:
    if not path:
        return None
    data = load_data(path)
    if nested_key and isinstance(data, dict):
        nested = data.get(nested_key)
        if isinstance(nested, dict):
            return nested
    return data if isinstance(data, dict) else None


def _load_plan(path: str) -> dict[str, Any]:
    data = load_data(path)
    if isinstance(data, dict):
        nested = data.get("volunteer_plan")
        if isinstance(nested, dict):
            return nested
        return data
    raise TypeError("Plan input must be a volunteer_plan object or a pipeline result containing volunteer_plan.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a generated volunteer plan to Markdown.")
    parser.add_argument("--plan", required=True, help="Volunteer plan JSON path.")
    parser.add_argument("--output", required=True, help="Markdown output path.")
    parser.add_argument("--final-review", help="Final review JSON path. Required for formal reports.")
    parser.add_argument("--risk-results", help="Optional risk results JSON path for confidence rendering.")
    parser.add_argument("--explanation-result", help="Optional explanation JSON path.")
    parser.add_argument("--source-documents", help="Optional source document JSON or case JSON path.")
    parser.add_argument("--draft-mode", action="store_true", help="Render a pre-review draft instead of a formal report.")
    args = parser.parse_args()

    plan = _load_plan(args.plan)
    final_review = _load_optional_object(args.final_review, "final_review")
    risk_results = _load_optional_list(args.risk_results, "results", "risk_results")
    explanation_result = _load_optional_object(args.explanation_result, "explanation_result")
    source_documents = _load_optional_list(args.source_documents, "source_documents")

    if not args.draft_mode:
        if not final_review:
            print("Formal report generation requires --final-review unless --draft-mode is used.", file=sys.stderr)
            return 1
        if not final_review.get("passed"):
            print("Final review did not pass. Blocking issues:", file=sys.stderr)
            for item in final_review.get("blocking_issues") or []:
                print(f"- {_line(item)}", file=sys.stderr)
            return 1

    text = render_markdown(
        plan,
        final_review=final_review,
        risk_results=risk_results,
        explanation_result=explanation_result,
        source_documents=source_documents,
        draft_mode=args.draft_mode,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
