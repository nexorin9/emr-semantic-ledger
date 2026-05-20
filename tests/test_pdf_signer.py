"""
测试会签单 PDF 生成器
"""

import os
import sys
import tempfile

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.equivalence_scorer import EquivalenceResult
from src.output.pdf_signer import PDFSignerGenerator


def test_pdf_signer_init():
    """测试 PDF 生成器初始化"""
    generator = PDFSignerGenerator(output_dir="output")
    assert generator.output_dir == "output"
    assert os.path.exists("output")
    print("✓ test_pdf_signer_init 通过")


def test_render_signoff_pdf():
    """测试 PDF 渲染"""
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
        EquivalenceResult(
            source_field="patient_name", target_field="patient_no",
            score=0.45, conflict_type="ambiguous",
            advice="语义模糊，建议人工会签",
            rule_confidence=0.3, rag_score=0.5
        ),
    ]

    project_info = {
        "project_name": "跨厂商病历系统迁移",
        "source_system": "HIS-A",
        "target_system": "HIS-B",
        "generated_by": "信息科工程师",
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        generator = PDFSignerGenerator(output_dir=tmpdir)
        pdf_path = generator.render_signoff_pdf(results, project_info,
                                                os.path.join(tmpdir, "test_signoff.pdf"))

        # 验证 PDF 生成
        assert os.path.exists(pdf_path), f"PDF 文件不存在: {pdf_path}"

        # 验证文件大小 > 0
        size = os.path.getsize(pdf_path)
        assert size > 0, f"PDF 文件为空: {size}"
        print(f"  PDF 大小: {size} bytes")

    print("✓ test_render_signoff_pdf 通过")


def test_pdf_contains_signoff_section():
    """测试 PDF 包含签字栏"""
    results = [
        EquivalenceResult(
            source_field="allergy_history", target_field="adverse_reaction",
            score=0.35, conflict_type="semantic_conflict",
            advice="存在语义冲突",
            rule_confidence=0.4, rag_score=0.3
        ),
    ]

    project_info = {
        "project_name": "测试项目",
        "source_system": "A系统",
        "target_system": "B系统",
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        generator = PDFSignerGenerator(output_dir=tmpdir)
        pdf_path = generator.render_signoff_pdf(results, project_info)

        assert os.path.exists(pdf_path)

        # 签字栏在 PDF 内容中（通过文件大小验证签字区存在）
        size = os.path.getsize(pdf_path)
        # 正常含签字栏的 PDF 应该 > 3KB
        assert size > 3000, f"PDF 可能缺少签字栏，大小仅 {size} bytes"

    print("✓ test_pdf_contains_signoff_section 通过")


def test_pdf_no_conflicts():
    """测试无冲突时的 PDF 生成"""
    results = [
        EquivalenceResult(
            source_field="patient_id", target_field="patient_id",
            score=0.95, conflict_type="none", advice="直接迁移",
            rule_confidence=1.0, rag_score=0.9
        ),
    ]

    project_info = {
        "project_name": "无冲突测试",
        "source_system": "A",
        "target_system": "B",
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        generator = PDFSignerGenerator(output_dir=tmpdir)
        pdf_path = generator.render_signoff_pdf(results, project_info)

        assert os.path.exists(pdf_path)
        assert os.path.getsize(pdf_path) > 0

    print("✓ test_pdf_no_conflicts 通过")


def test_pdf_output_dir_creation():
    """测试输出目录自动创建"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = os.path.join(tmpdir, "subdir", "output")
        generator = PDFSignerGenerator(output_dir=output_dir)

        results = [
            EquivalenceResult(
                source_field="f1", target_field="f2",
                score=0.5, conflict_type="none", advice="",
                rule_confidence=0.5, rag_score=0.5
            ),
        ]
        project_info = {"project_name": "测试", "source_system": "A", "target_system": "B"}

        pdf_path = generator.render_signoff_pdf(results, project_info)

        assert os.path.exists(pdf_path)

    print("✓ test_pdf_output_dir_creation 通过")


if __name__ == "__main__":
    test_pdf_signer_init()
    test_render_signoff_pdf()
    test_pdf_contains_signoff_section()
    test_pdf_no_conflicts()
    test_pdf_output_dir_creation()

    print("\n所有测试通过!")