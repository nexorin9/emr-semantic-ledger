"""
测试冲突矩阵生成器
"""

import os
import sys
import tempfile
import json
import csv

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.equivalence_scorer import EquivalenceResult
from src.output.matrix_generator import ConflictMatrixGenerator


def test_generate_matrix():
    """测试矩阵生成"""
    results = [
        EquivalenceResult(
            source_field="patient_id", target_field="patient_id",
            score=0.95, conflict_type="none", advice="建议直接迁移",
            rule_confidence=1.0, rag_score=0.9
        ),
        EquivalenceResult(
            source_field="allergy_history", target_field="adverse_reaction",
            score=0.35, conflict_type="semantic_conflict",
            advice="存在语义冲突，建议人工确认",
            rule_confidence=0.4, rag_score=0.3
        ),
        EquivalenceResult(
            source_field="diagnose_code", target_field="",
            score=0.2, conflict_type="missing_mapping",
            advice="目标系统无对应字段",
            rule_confidence=0.1, rag_score=0.0
        ),
    ]

    generator = ConflictMatrixGenerator(output_dir="output")
    matrix = generator.generate_matrix(results, "HISA", "HISB")

    assert matrix["total_pairs"] == 3, f"期望 3，实际 {matrix['total_pairs']}"
    assert matrix["conflict_count"] == 2, f"期望 2，实际 {matrix['conflict_count']}"
    assert matrix["semantic_conflict"] == 1, f"期望 1，实际 {matrix['semantic_conflict']}"
    assert matrix["missing_mapping"] == 1, f"期望 1，实际 {matrix['missing_mapping']}"

    print("✓ test_generate_matrix 通过")


def test_save_matrix_csv():
    """测试 CSV 保存"""
    results = [
        EquivalenceResult(
            source_field="patient_id", target_field="patient_id",
            score=0.95, conflict_type="none", advice="建议直接迁移",
            rule_confidence=1.0, rag_score=0.9
        ),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        generator = ConflictMatrixGenerator(output_dir=tmpdir)
        csv_path = generator.save_matrix_csv(results, os.path.join(tmpdir, "test_matrix.csv"))

        assert os.path.exists(csv_path), f"CSV 文件不存在: {csv_path}"

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 1, f"期望 1 行，实际 {len(rows)}"
        assert rows[0]["source_field"] == "patient_id"
        assert rows[0]["target_field"] == "patient_id"

    print("✓ test_save_matrix_csv 通过")


def test_save_matrix_json():
    """测试 JSON 保存"""
    results = [
        EquivalenceResult(
            source_field="allergy_history", target_field="adverse_reaction",
            score=0.35, conflict_type="semantic_conflict",
            advice="存在语义冲突", rule_confidence=0.4, rag_score=0.3
        ),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        generator = ConflictMatrixGenerator(output_dir=tmpdir)
        json_path = generator.save_matrix_json(results, "HISA", "HISB",
                                                os.path.join(tmpdir, "test_matrix.json"))

        assert os.path.exists(json_path), f"JSON 文件不存在: {json_path}"

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["total_pairs"] == 1
        assert data["conflict_count"] == 1
        assert data["matrix"][0]["source_field"] == "allergy_history"

    print("✓ test_save_matrix_json 通过")


def test_filter_by_conflict_type():
    """测试冲突类型过滤"""
    results = [
        EquivalenceResult(source_field="f1", target_field="t1", score=0.9,
                          conflict_type="none", advice="", rule_confidence=0.9, rag_score=0.9),
        EquivalenceResult(source_field="f2", target_field="t2", score=0.3,
                          conflict_type="semantic_conflict", advice="", rule_confidence=0.3, rag_score=0.3),
        EquivalenceResult(source_field="f3", target_field="t3", score=0.2,
                          conflict_type="missing_mapping", advice="", rule_confidence=0.2, rag_score=0.2),
        EquivalenceResult(source_field="f4", target_field="t4", score=0.4,
                          conflict_type="ambiguous", advice="", rule_confidence=0.4, rag_score=0.4),
    ]

    generator = ConflictMatrixGenerator()

    semantic = generator.filter_by_conflict_type(results, "semantic_conflict")
    assert len(semantic) == 1, f"期望 1 个语义冲突，实际 {len(semantic)}"

    missing = generator.filter_by_conflict_type(results, "missing_mapping")
    assert len(missing) == 1, f"期望 1 个缺失映射，实际 {len(missing)}"

    ambiguous = generator.filter_by_conflict_type(results, "ambiguous")
    assert len(ambiguous) == 1, f"期望 1 个模糊，实际 {len(ambiguous)}"

    none_filter = generator.filter_by_conflict_type(results, "none")
    assert len(none_filter) == 1, f"期望 1 个无冲突，实际 {len(none_filter)}"

    print("✓ test_filter_by_conflict_type 通过")


def test_get_conflict_summary():
    """测试冲突摘要"""
    results = [
        EquivalenceResult(source_field="f1", target_field="t1", score=0.95,
                          conflict_type="none", advice="", rule_confidence=1.0, rag_score=0.9),
        EquivalenceResult(source_field="f2", target_field="t2", score=0.3,
                          conflict_type="semantic_conflict", advice="", rule_confidence=0.3, rag_score=0.3),
        EquivalenceResult(source_field="f3", target_field="t3", score=0.2,
                          conflict_type="missing_mapping", advice="", rule_confidence=0.2, rag_score=0.2),
    ]

    generator = ConflictMatrixGenerator()
    summary = generator.get_conflict_summary(results)

    assert summary["total_pairs"] == 3
    assert summary["conflict_count"] == 2
    assert summary["no_conflict_count"] == 1
    assert summary["semantic_conflict"] == 1
    assert summary["missing_mapping"] == 1
    assert summary["conflict_rate"] > 0, "冲突率应该 > 0"

    print("✓ test_get_conflict_summary 通过")


def test_matrix_column_integrity():
    """测试矩阵列完整性"""
    results = [
        EquivalenceResult(
            source_field="patient_id", target_field="patient_id",
            score=0.95, conflict_type="none", advice="直接迁移",
            rule_confidence=1.0, rag_score=0.9,
            matched_rule_type="exact_match",
            explanation="精确匹配"
        ),
    ]

    generator = ConflictMatrixGenerator(output_dir="output")
    matrix = generator.generate_matrix(results)

    assert len(matrix["matrix"]) == 1
    row = matrix["matrix"][0]

    required_cols = ["source_field", "target_field", "score",
                     "conflict_type", "migration_advice",
                     "rule_confidence", "rag_score",
                     "matched_rule_type", "explanation"]

    for col in required_cols:
        assert col in row, f"缺少列: {col}"

    print("✓ test_matrix_column_integrity 通过")


if __name__ == "__main__":
    test_generate_matrix()
    test_save_matrix_csv()
    test_save_matrix_json()
    test_filter_by_conflict_type()
    test_get_conflict_summary()
    test_matrix_column_integrity()

    print("\n所有测试通过!")