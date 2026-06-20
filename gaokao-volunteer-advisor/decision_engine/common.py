"""Shared helpers for the Gaokao volunteer advisor decision engine."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml
from jsonschema import Draft202012Validator

# Windows默认编码(GBK/cp936)无法输出Unicode字符(如⚠️)，强制UTF-8。
_enc = (getattr(sys.stdout, "encoding", None) or "").lower().replace("-", "")
if _enc and _enc not in ("utf8", "utf8sig") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
del _enc


ROOT = Path(__file__).resolve().parents[1]


def load_data(path: str | Path) -> Any:
    file_path = Path(path)
    try:
        text = file_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise FileNotFoundError(f"文件不存在：{file_path}。请检查路径是否正确。") from None
    except OSError as exc:
        raise OSError(f"无法读取文件 {file_path}：{exc}") from exc
    if file_path.suffix.lower() in {".yaml", ".yml"}:
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            raise yaml.YAMLError(f"YAML 格式错误，无法解析 {file_path}：{exc}") from exc
        if data is None:
            raise ValueError(f"YAML 文件 {file_path} 内容为空。")
        return data
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise json.JSONDecodeError(f"JSON 格式错误，无法解析 {file_path}：{exc}", exc.doc, exc.pos) from exc


def write_json(path: str | Path, data: Any) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def schema_path(name: str) -> Path:
    return ROOT / "shared" / "schemas" / f"{name}.schema.json"


def validate_schema(instance: Any, schema_name: str) -> list[str]:
    schema = load_data(schema_path(schema_name))
    validator = Draft202012Validator(schema)
    return [
        f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    ]


def list_from_payload(payload: Any, key: str) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        value = payload.get(key)
        if isinstance(value, list):
            return value
        if value is not None:
            return [value]
    return []


def text_values(values: Iterable[Any] | None) -> list[str]:
    if not values:
        return []
    result: list[str] = []
    for value in values:
        if isinstance(value, str):
            result.append(value)
        elif isinstance(value, dict):
            name = value.get("major_name") or value.get("name") or value.get("label")
            if name:
                result.append(str(name))
            category = value.get("major_category")
            if category:
                result.append(str(category))
    return list(dict.fromkeys(result))


def has_overlap(left: Iterable[str], right: Iterable[str]) -> bool:
    left_values = {value.strip() for value in left if value and value.strip()}
    right_values = {value.strip() for value in right if value and value.strip()}
    if not left_values or not right_values:
        return False
    for left_value in left_values:
        for right_value in right_values:
            if left_value == right_value or left_value in right_value or right_value in left_value:
                return True
    return False


def all_overlap(left: Iterable[str], right: Iterable[str]) -> bool:
    left_values = [value.strip() for value in left if value and value.strip()]
    if not left_values:
        return False
    return all(has_overlap([value], right) for value in left_values)


def historical_ranks(unit: dict[str, Any]) -> list[int]:
    ranks: list[int] = []
    for record in unit.get("historical_admission") or []:
        rank = record.get("min_rank") or record.get("lowest_rank") or record.get("rank")
        if isinstance(rank, int) and rank > 0:
            ranks.append(rank)
    return ranks


def plan_change_rate(unit: dict[str, Any]) -> float | None:
    current = unit.get("plan_count")
    previous = unit.get("last_year_plan_count")
    if isinstance(current, int) and isinstance(previous, int) and previous > 0:
        return (current - previous) / previous
    return None


def median_int(values: list[int]) -> int | None:
    if not values:
        return None
    return int(statistics.median(values))


def rank_volatility(ranks: list[int]) -> float | None:
    """Coefficient of variation (stdev/mean) for historical ranks.

    A value > 0.15 suggests significant year-to-year volatility (大小年).
    Returns None when fewer than 2 data points.
    """
    if len(ranks) < 2:
        return None
    mean = statistics.mean(ranks)
    return statistics.stdev(ranks) / mean if mean else None


@dataclass
class CliResult:
    valid: bool
    errors: list[str]
    warnings: list[str]
    corrections: list[str] = None  # pyright: ignore[reportArgumentType]

    def __post_init__(self):
        if self.corrections is None:
            object.__setattr__(self, "corrections", [])

    def to_dict(self) -> dict[str, Any]:
        d = {"valid": self.valid, "errors": self.errors, "warnings": self.warnings}
        if self.corrections:
            d["corrections"] = self.corrections
        return d


def add_io_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--input", required=True, help="Input JSON or YAML file.")
    parser.add_argument("--output", help="Optional output JSON path.")


# ── Shared risk level labels (single source of truth) ───────────────────────

ADMISSION_LABELS: dict[str, str] = {
    "S0": "禁止填报",
    "S1": "极高风险",
    "S2": "冲刺",
    "S3": "偏冲",
    "S4": "稳妥",
    "S5": "保底",
    "S6": "过度保守",
}

ADJUSTMENT_LABELS: dict[str, str] = {
    "T0": "无调剂风险",
    "T1": "低调剂风险",
    "T2": "中调剂风险",
    "T3": "高调剂风险",
    "T4": "不可接受",
}

RISK_ORDER: list[str] = ["S0", "S1", "S2", "S3", "S4", "S5", "S6"]

VOLATILITY_THRESHOLD: float = 0.15
