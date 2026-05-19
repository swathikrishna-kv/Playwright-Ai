from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from src.agent import GeneratedSuite, generate_suite_with_agent
from src.excel_parser import group_test_cases_by_feature, parse_test_cases

logger = logging.getLogger(__name__)


@dataclass
class GeneratedFeatureOutput:
    feature_name: str
    output_dir: Path
    page_object_file: Path
    page_actions_file: Path
    tests_file: Path
    conftest_file: Path


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower()).strip("_")
    return cleaned or "feature"


def _write_feature_suite(output_root: Path, suite: GeneratedSuite) -> GeneratedFeatureOutput:
    feature_slug = _slug(suite.feature_name)
    feature_dir = output_root / feature_slug
    feature_dir.mkdir(parents=True, exist_ok=True)

    page_object_file = feature_dir / f"{feature_slug}_po.py"
    page_actions_file = feature_dir / f"{feature_slug}_page.py"
    tests_file = feature_dir / f"test_{feature_slug}.py"
    conftest_file = feature_dir / "conftest.py"

    page_object_file.write_text(suite.page_object_code.strip() + "\n", encoding="utf-8")
    page_actions_file.write_text(suite.page_actions_code.strip() + "\n", encoding="utf-8")
    tests_file.write_text(suite.test_code.strip() + "\n", encoding="utf-8")
    conftest_file.write_text(suite.conftest_code.strip() + "\n", encoding="utf-8")

    return GeneratedFeatureOutput(
        feature_name=suite.feature_name,
        output_dir=feature_dir,
        page_object_file=page_object_file,
        page_actions_file=page_actions_file,
        tests_file=tests_file,
        conftest_file=conftest_file,
    )


def generate_from_excel(
    input_excel: str | Path,
    output_dir: str | Path,
    model: str,
    workspace_root: str | Path,
) -> list[GeneratedFeatureOutput]:
    excel_path = Path(input_excel)
    output_root = Path(output_dir)
    output_root.mkdir(parents=True, exist_ok=True)

    test_cases = parse_test_cases(excel_path)
    if not test_cases:
        raise ValueError("No valid test cases were parsed from the provided Excel sheet.")

    grouped = group_test_cases_by_feature(test_cases)

    outputs: list[GeneratedFeatureOutput] = []
    for feature_name, cases in grouped.items():
        logger.info(
            "generate_from_excel: feature=%s cases=%s",
            feature_name,
            len(cases),
        )
        suite = generate_suite_with_agent(
            feature_name=feature_name,
            cases=cases,
            workspace_root=workspace_root,
            model=model,
        )
        out = _write_feature_suite(output_root, suite)
        logger.info("wrote suite to %s", out.output_dir)
        outputs.append(out)
    return outputs
