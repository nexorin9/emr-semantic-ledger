"""
数据契约校验器
校验解析后的字段定义是否满足最小数据契约
"""
from typing import List, Tuple

from .parser import FieldDefinition


def validate_field_definitions(fields: List[FieldDefinition]) -> Tuple[bool, List[str]]:
    """
    校验字段定义列表是否满足最小数据契约

    校验规则：
    - field_name 非空
    - system_name 为已知值（source/target）
    - 同一 system 内 field_name 不重复

    Returns:
        (is_valid, errors): 校验是否通过及错误列表
    """
    errors = []

    # 规则1: field_name 非空
    for idx, field in enumerate(fields):
        if not field.field_name or not field.field_name.strip():
            errors.append(f"字段 #{idx+1}: field_name 不能为空")

    # 规则2: system_name 为已知值（已在 parser.py 的 Pydantic 模型校验）
    # 此处再次确认，防止直接绕过模型构造
    for idx, field in enumerate(fields):
        if field.system_name not in ("source", "target"):
            errors.append(f"字段 '{field.field_name}': system_name 必须是 'source' 或 'target'，实际为 '{field.system_name}'")

    # 规则3: 同一 system 内 field_name 不重复
    source_names = {}
    target_names = {}
    for field in fields:
        if field.system_name == "source":
            if field.field_name in source_names:
                errors.append(f"源系统字段名重复: '{field.field_name}'（第 {source_names[field.field_name]} 行已出现）")
            source_names[field.field_name] = field.field_name
        else:
            if field.field_name in target_names:
                errors.append(f"目标系统字段名重复: '{field.field_name}'（第 {target_names[field.field_name]} 行已出现）")
            target_names[field.field_name] = field.field_name

    is_valid = len(errors) == 0
    return is_valid, errors