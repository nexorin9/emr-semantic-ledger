"""
数据契约校验器测试
"""
import pytest
from pydantic import ValidationError

from src.data.parser import FieldDefinition
from src.data.validator import validate_field_definitions


def test_valid_fields_pass():
    """有效字段应通过校验"""
    fields = [
        FieldDefinition(field_name="patient_id", field_type="string", system_name="source"),
        FieldDefinition(field_name="patient_id", field_type="string", system_name="target"),
        FieldDefinition(field_name="diagnose_code", field_type="string", system_name="source"),
    ]
    is_valid, errors = validate_field_definitions(fields)
    assert is_valid is True
    assert len(errors) == 0


def test_empty_field_name_fails_at_model_construction():
    """空 field_name 在模型构造时即报错"""
    with pytest.raises(ValidationError) as exc_info:
        FieldDefinition(field_name="", field_type="string", system_name="source")
    assert "field_name 不能为空" in str(exc_info.value)


def test_whitespace_field_name_fails_at_model_construction():
    """空白 field_name 在模型构造时即报错"""
    with pytest.raises(ValidationError) as exc_info:
        FieldDefinition(field_name="   ", field_type="string", system_name="source")
    assert "field_name 不能为空" in str(exc_info.value)


def test_invalid_system_name_fails_at_model_construction():
    """无效 system_name 在模型构造时即报错"""
    with pytest.raises(ValidationError) as exc_info:
        FieldDefinition(field_name="patient_id", field_type="string", system_name="invalid")
    assert "system_name 必须是" in str(exc_info.value)


def test_duplicate_field_name_in_source_fails():
    """源系统内字段名重复应报错"""
    fields = [
        FieldDefinition(field_name="patient_id", field_type="string", system_name="source"),
        FieldDefinition(field_name="patient_id", field_type="string", system_name="source"),
    ]
    is_valid, errors = validate_field_definitions(fields)
    assert is_valid is False
    assert any("重复" in e for e in errors)


def test_duplicate_field_name_in_target_fails():
    """目标系统内字段名重复应报错"""
    fields = [
        FieldDefinition(field_name="patient_id", field_type="string", system_name="target"),
        FieldDefinition(field_name="patient_id", field_type="string", system_name="target"),
    ]
    is_valid, errors = validate_field_definitions(fields)
    assert is_valid is False
    assert any("重复" in e for e in errors)


def test_cross_system_duplicate_allowed():
    """跨系统字段名重复是允许的"""
    fields = [
        FieldDefinition(field_name="patient_id", field_type="string", system_name="source"),
        FieldDefinition(field_name="patient_id", field_type="string", system_name="target"),
    ]
    is_valid, errors = validate_field_definitions(fields)
    assert is_valid is True
    assert len(errors) == 0


def test_validator_catches_duplicate_after_model_validation():
    """校验器能捕获重复字段名（模型已通过的情况）"""
    # 通过字典构造绕过 Pydantic 校验（模拟直接绕过模型的情况）
    # 实际上 parse_csv/parse_json 等会调用 FieldDefinition 模型，所以这种情况不会发生
    # 但保留此测试以防直接绕过模型构造
    fields_data = [
        {"field_name": "patient_id", "field_type": "string", "system_name": "source"},
        {"field_name": "patient_id", "field_type": "string", "system_name": "source"},
    ]
    fields = [FieldDefinition(**d) for d in fields_data]
    is_valid, errors = validate_field_definitions(fields)
    assert is_valid is False
    assert any("重复" in e for e in errors)