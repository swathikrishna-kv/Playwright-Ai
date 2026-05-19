from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


REQUIRED_COLUMNS = {
    "id": "id",
    "feature": "feature",
    "source": "source",
    "type": "type",
    "title": "title",
    "preconditions": "preconditions",
    "steps": "steps",
    "expected result": "expected_result",
}


@dataclass
class TestCase:
    id: str
    feature: str
    source: str
    case_type: str
    title: str
    preconditions: str
    steps: str
    expected_result: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["type"] = data.pop("case_type")
        return data


def _normalize_header(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def _normalize_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _read_header_index_map(header_row: tuple[Any, ...]) -> dict[str, int]:
    indexes: dict[str, int] = {}
    for idx, cell_value in enumerate(header_row):
        normalized = _normalize_header(cell_value)
        if normalized in REQUIRED_COLUMNS:
            indexes[REQUIRED_COLUMNS[normalized]] = idx

    missing = [mapped for mapped in REQUIRED_COLUMNS.values() if mapped not in indexes]
    if missing:
        raise ValueError(
            "Excel file is missing required columns: "
            + ", ".join(sorted(missing))
            + ". Required headers: "
            + ", ".join(REQUIRED_COLUMNS.keys())
        )
    return indexes


def parse_test_cases(excel_path: str | Path) -> list[TestCase]:
    path = Path(excel_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {path}")

    workbook = load_workbook(filename=path, data_only=True)
    sheet = workbook.active

    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []

    header_map = _read_header_index_map(rows[0])
    cases: list[TestCase] = []

    for row in rows[1:]:
        if row is None:
            continue
        values = list(row)
        if all(v is None or str(v).strip() == "" for v in values):
            continue

        feature = _normalize_value(values[header_map["feature"]])
        title = _normalize_value(values[header_map["title"]])
        steps = _normalize_value(values[header_map["steps"]])
        expected = _normalize_value(values[header_map["expected_result"]])
        if not feature or not title or not steps or not expected:
            # Skip malformed rows with missing core test data.
            continue

        case = TestCase(
            id=_normalize_value(values[header_map["id"]]),
            feature=feature,
            source=_normalize_value(values[header_map["source"]]),
            case_type=_normalize_value(values[header_map["type"]]),
            title=title,
            preconditions=_normalize_value(values[header_map["preconditions"]]),
            steps=steps,
            expected_result=expected,
        )
        cases.append(case)

    return cases


def group_test_cases_by_feature(test_cases: list[TestCase]) -> dict[str, list[TestCase]]:
    grouped: dict[str, list[TestCase]] = {}
    for case in test_cases:
        key = case.feature.strip() or "ungrouped"
        grouped.setdefault(key, []).append(case)
    return grouped
