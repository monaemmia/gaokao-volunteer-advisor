"""Validate candidate profile payloads."""

from __future__ import annotations

import argparse
from typing import Any

from .common import ROOT, CliResult, add_io_args, load_data, validate_schema, write_json


# ---------------------------------------------------------------------------
# Province exam model knowledge base helpers
# ---------------------------------------------------------------------------

def _load_province_exam_model() -> dict:
    path = ROOT / "shared" / "config" / "province_exam_model.yaml"
    if not path.exists():
        return {}
    try:
        return load_data(path)
    except Exception:
        return {}


def _infer_exam_model(province: str, year: int) -> tuple[str | None, bool]:
    """Return (expected_model, is_reform_first_year). None if no data available."""
    config = _load_province_exam_model()
    prov = config.get("provinces", {}).get(province)
    if not prov:
        return None, False
    reform_year = prov.get("reform_year")
    model = prov.get("model")
    if reform_year is None or model is None:
        return None, False
    if year < reform_year:
        return "传统文理", False
    if year == reform_year:
        return model, True
    return model, False


def _normalize_subject_category(category: str, province: str) -> str:
    """Convert old subject category names (理工/文科) to new names (物理类/历史类)."""
    config = _load_province_exam_model()
    aliases = config.get("provinces", {}).get(province, {}).get("subject_category_aliases", {})
    return aliases.get(category, category)


def _normalize_batch(batch: str, province: str, year: int) -> str | None:
    """Return the canonical batch name if the given name is a legacy alias, else None."""
    config = _load_province_exam_model()
    prov = config.get("provinces", {}).get(province, {})
    reform_year = prov.get("reform_year")
    if reform_year is None or year < reform_year:
        return None  # traditional system, batch names unchanged
    return prov.get("batch_merge", {}).get(batch)


# ---------------------------------------------------------------------------
# Rank-score consistency helpers
# ---------------------------------------------------------------------------

def _load_rank_checkpoints() -> dict:
    path = ROOT / "shared" / "config" / "rank_checkpoints.yaml"
    if not path.exists():
        return {}
    try:
        return load_data(path)
    except Exception:
        return {}


def _interpolate_rank(score: int, checkpoints: list[dict]) -> tuple[int, int] | None:
    """
    Interpolate expected (min_rank, max_rank) for a score using sorted checkpoints.
    Returns None if score is outside the checkpoint range.
    """
    by_score = sorted(checkpoints, key=lambda c: c["score"], reverse=True)
    for i in range(len(by_score) - 1):
        hi = by_score[i]
        lo = by_score[i + 1]
        if lo["score"] <= score <= hi["score"]:
            ratio = (hi["score"] - score) / max(hi["score"] - lo["score"], 1)
            expected = hi["cumulative_rank"] + ratio * (lo["cumulative_rank"] - hi["cumulative_rank"])
            margin = max(expected * 0.30, 500)
            return max(1, int(expected - margin)), int(expected + margin)
    return None


def _check_rank_score_consistency(
    province: str, year: int, subject_category: str, score: float, rank: int,
    tolerance_percent: int = 30,
) -> str | None:
    """Return an error string if (score, rank) pair is inconsistent with official data, else None."""
    cfg = _load_rank_checkpoints()
    tolerance_percent = cfg.get("tolerance_percent", tolerance_percent)

    # Try normalized category name first, then raw
    normalized = _normalize_subject_category(subject_category, province)
    keys = [
        f"{province}_{year}_{normalized}",
        f"{province}_{year}_{subject_category}",
    ]
    cp_entry = None
    for key in keys:
        entry = cfg.get("categories", {}).get(key)
        if entry and entry.get("verified") and entry.get("checkpoints"):
            cp_entry = entry
            break

    if cp_entry is None:
        return None  # No verified data to validate against

    checkpoints = cp_entry["checkpoints"]
    if len(checkpoints) < 2:
        return None

    rank_range = _interpolate_rank(int(score), checkpoints)
    if rank_range is None:
        return None

    lo, hi = rank_range
    if not (lo <= rank <= hi):
        return (
            f"score({int(score)}) 与 rank({rank:,}) 数据存在矛盾："
            f"依据{province}{year}年官方一分一段表，{int(score)}分对应位次预期在"
            f" {lo:,}–{hi:,} 之间（±{tolerance_percent}%容差），但报告位次为 {rank:,}。"
            "请登录省招考院官网用准考证号查询真实位次后再填报。"
        )
    return None


# ---------------------------------------------------------------------------
# Main validator
# ---------------------------------------------------------------------------

def validate_candidate(candidate: dict[str, Any]) -> CliResult:
    errors = validate_schema(candidate, "candidate_profile")
    warnings: list[str] = []
    corrections: list[str] = []

    if candidate.get("score") is None:
        errors.append("score: required for formal planning")
    if candidate.get("rank") is None:
        errors.append("rank: required for formal planning")
    if not candidate.get("province"):
        errors.append("province: required for province adapter loading")
    if not candidate.get("target_batch"):
        errors.append("target_batch: required for admission unit matching")

    province = candidate.get("province", "")
    year = candidate.get("year")
    score = candidate.get("score")
    rank = candidate.get("rank")

    # ── P0-1: Province + year → exam model auto-inference ──────────────
    if province and year:
        expected_model, is_first_year = _infer_exam_model(province, int(year))
        reported_model = candidate.get("exam_model") or ""

        if expected_model:
            if reported_model and reported_model not in {"待核对", ""} and reported_model != expected_model:
                warnings.append(
                    f"exam_model 不匹配：{province}{year}年应为「{expected_model}」，"
                    f"但报告值为「{reported_model}」。"
                    "已自动修正为推断值，如有疑问请以省招考院官方公告为准。"
                )
                corrections.append(
                    f"exam_model：已从「{reported_model}」自动修正为「{expected_model}」"
                    f"（{province}{year}年）。"
                )
                candidate["exam_model"] = expected_model
            if not reported_model or reported_model == "待核对":
                warnings.append(
                    f"exam_model 已自动推断为「{expected_model}」"
                    f"（{province}{year}年）。如有疑问请以省招考院官方公告为准。"
                )

            if is_first_year:
                warnings.append(
                    f"⚠️ 新高考改革元年风险：{year}年是{province}实施新高考（{expected_model}）的第一年。"
                    "历史录取位次数据均来自旧制度，物理类/历史类与原理工/文科考生群体结构已改变，"
                    "位次对比参考价值有限。所有S级估算均需标注此风险。"
                )

        # ── P0-2: Batch name normalization ─────────────────────────────
        target_batch = candidate.get("target_batch", "")
        if target_batch:
            canonical = _normalize_batch(target_batch, province, int(year))
            if canonical:
                warnings.append(
                    f"target_batch「{target_batch}」在{province}{year}年已合并，"
                    f"规范名称应为「{canonical}」。"
                    "已自动识别，不影响分析；填报时请以省招考院当年批次名称为准。"
                )

        # ── P0-3: Subject category normalization + rank-score consistency ──
        subject_category = candidate.get("subject_category", "")
        if subject_category and expected_model and expected_model != "传统文理":
            normalized_cat = _normalize_subject_category(subject_category, province)
            if normalized_cat != subject_category:
                warnings.append(
                    f"subject_category「{subject_category}」是旧制度名称，"
                    f"在{province}{year}年新高考中对应「{normalized_cat}」。"
                )

        if score is not None and rank is not None:
            subject_category_for_check = _normalize_subject_category(
                candidate.get("subject_category", ""), province
            )
            consistency_error = _check_rank_score_consistency(
                province, int(year), subject_category_for_check, float(score), int(rank)
            )
            if consistency_error:
                errors.append(consistency_error)

    exam_model = str(candidate.get("exam_model") or "")
    if exam_model in {"3+1+2", "3+3"} and not candidate.get("selected_subjects"):
        if any("exam_model" in c for c in corrections):
            warnings.append(
                "selected_subjects: exam_model已自动修正，但缺少选科信息。"
                "建议补充以保证科目匹配准确，否则按传统省份隐式推断。"
            )
        else:
            errors.append("selected_subjects: required when exam_model is 3+1+2 or 3+3")

    preferred = set(candidate.get("preferred_majors") or [])
    rejected = set(candidate.get("absolutely_rejected_majors") or [])
    conflict = sorted(preferred.intersection(rejected))
    if conflict:
        errors.append(f"major_preferences: preferred and absolutely rejected overlap: {', '.join(conflict)}")

    if candidate.get("budget_per_year") is not None and not candidate.get("budget_type"):
        warnings.append("budget_type: budget_per_year is set but budget_type is missing")
    if candidate.get("can_accept_adjustment") is None:
        warnings.append("can_accept_adjustment: missing; adjustment risk cannot be fully evaluated")
    if not candidate.get("career_goals"):
        warnings.append("career_goals: missing; career-path fit explanation will be weak")

    # Policy bonus points and effective rank cross-validation
    bonus = candidate.get("policy_bonus_points")
    effective_rank = candidate.get("effective_rank")
    raw_rank = candidate.get("rank")
    if bonus and isinstance(bonus, int) and bonus > 0 and not effective_rank:
        warnings.append(
            f"policy_bonus_points={bonus} 但缺少 effective_rank；"
            "加分后实际投档位次可能明显优于原始位次，建议补充 effective_rank 以确保 S 级计算准确。"
        )
    if effective_rank and raw_rank:
        if not isinstance(effective_rank, int) or not isinstance(raw_rank, int):
            warnings.append("effective_rank 和 rank 应均为整数。")
        elif effective_rank > raw_rank:
            errors.append(
                f"effective_rank({effective_rank}) > rank({raw_rank})："
                "加分后实际位次应优于（数值小于）原始位次，请检查数据。"
            )

    return CliResult(valid=not errors, errors=errors, warnings=warnings, corrections=corrections)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a candidate profile.")
    add_io_args(parser)
    args = parser.parse_args()
    payload = load_data(args.input)
    candidate = payload.get("candidate_profile", payload) if isinstance(payload, dict) else payload
    result = validate_candidate(candidate)
    output = result.to_dict()
    if args.output:
        write_json(args.output, output)
    else:
        print_json(output)
    return 0 if result.valid else 1


def print_json(data: Any) -> None:
    import json

    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
