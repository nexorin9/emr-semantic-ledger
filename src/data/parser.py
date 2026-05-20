"""
数据采集/解析模块
解析 CSV/Excel/JSON 格式的字段定义
"""
import csv
import json
from pathlib import Path
from typing import List, Union

import pandas as pd
from pydantic import BaseModel, field_validator


class FieldDefinition(BaseModel):
    """字段定义模型"""
    field_name: str
    field_type: str
    field_description: str = ""
    table_name: str = ""
    system_name: str  # source 或 target

    @field_validator("field_name")
    @classmethod
    def field_name_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("field_name 不能为空")
        return v.strip()

    @field_validator("system_name")
    @classmethod
    def system_name_valid(cls, v: str) -> str:
        if v not in ("source", "target"):
            raise ValueError("system_name 必须是 'source' 或 'target'")
        return v


def parse_csv(path: Union[str, Path]) -> List[FieldDefinition]:
    """解析 CSV 格式的字段定义"""
    fields = []
    df = pd.read_csv(path)
    required_cols = {"field_name", "system_name"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"CSV 缺少必需列: {missing}")

    for _, row in df.iterrows():
        fields.append(FieldDefinition(
            field_name=str(row.get("field_name", "")),
            field_type=str(row.get("field_type", "string")),
            field_description=str(row.get("field_description", "")),
            table_name=str(row.get("table_name", "")),
            system_name=str(row.get("system_name", "source"))
        ))
    return fields


def parse_json(path: Union[str, Path]) -> List[FieldDefinition]:
    """解析 JSON 格式的字段定义"""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        items = data
    elif isinstance(data, dict) and "fields" in data:
        items = data["fields"]
    else:
        raise ValueError("JSON 格式不支持，应为字段数组或包含 'fields' 键的对象")

    fields = []
    for item in items:
        fields.append(FieldDefinition(**item))
    return fields


def parse_excel(path: Union[str, Path]) -> List[FieldDefinition]:
    """解析 Excel 格式的字段定义"""
    df = pd.read_excel(path)
    required_cols = {"field_name", "system_name"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Excel 缺少必需列: {missing}")

    fields = []
    for _, row in df.iterrows():
        fields.append(FieldDefinition(
            field_name=str(row.get("field_name", "")),
            field_type=str(row.get("field_type", "string")),
            field_description=str(row.get("field_description", "")),
            table_name=str(row.get("table_name", "")),
            system_name=str(row.get("system_name", "source"))
        ))
    return fields


def parse_field_definitions(file_path: Union[str, Path]) -> List[FieldDefinition]:
    """统一入口，自动识别格式解析字段定义"""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        return parse_csv(path)
    elif suffix == ".json":
        return parse_json(path)
    elif suffix in (".xls", ".xlsx"):
        return parse_excel(path)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}，仅支持 CSV/JSON/Excel")