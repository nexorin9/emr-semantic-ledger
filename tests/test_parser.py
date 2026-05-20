"""Parser 模块测试"""
import csv
import json
import tempfile
from pathlib import Path

import pytest

from src.data.parser import (
    FieldDefinition,
    parse_csv,
    parse_json,
    parse_excel,
    parse_field_definitions,
)


class TestFieldDefinition:
    def test_valid_field(self):
        f = FieldDefinition(
            field_name="patient_id",
            field_type="string",
            field_description="患者ID",
            table_name="patient",
            system_name="source"
        )
        assert f.field_name == "patient_id"
        assert f.system_name == "source"

    def test_empty_field_name_raises(self):
        with pytest.raises(ValueError, match="field_name 不能为空"):
            FieldDefinition(
                field_name="",
                field_type="string",
                system_name="source"
            )

    def test_invalid_system_name_raises(self):
        with pytest.raises(ValueError, match="system_name 必须是"):
            FieldDefinition(
                field_name="patient_id",
                field_type="string",
                system_name="invalid"
            )

    def test_field_name_stripped(self):
        f = FieldDefinition(
            field_name="  patient_id  ",
            field_type="string",
            system_name="source"
        )
        assert f.field_name == "patient_id"


class TestCsvParser:
    def test_parse_csv_basic(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["field_name", "field_type", "field_description", "table_name", "system_name"])
            writer.writerow(["patient_id", "string", "患者ID", "patient", "source"])
            writer.writerow(["diagnose_code", "string", "诊断编码", "diagnosis", "target"])
            path = f.name

        try:
            fields = parse_csv(path)
            assert len(fields) == 2
            assert fields[0].field_name == "patient_id"
            assert fields[1].system_name == "target"
        finally:
            Path(path).unlink()

    def test_parse_csv_missing_field_name(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["field_type", "system_name"])
            writer.writerow(["string", "source"])
            path = f.name

        with pytest.raises(ValueError, match="CSV 缺少必需列"):
            parse_csv(path)
        Path(path).unlink()

    def test_parse_csv_duplicate_fields(self):
        """检测重复字段名（允许存在，仅记录）"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["field_name", "field_type", "system_name"])
            writer.writerow(["patient_id", "string", "source"])
            writer.writerow(["patient_id", "string", "source"])
            path = f.name

        fields = parse_csv(path)
        assert len(fields) == 2
        assert fields[0].field_name == fields[1].field_name
        Path(path).unlink()


class TestJsonParser:
    def test_parse_json_list(self):
        data = [
            {"field_name": "patient_id", "field_type": "string", "system_name": "source"},
            {"field_name": "diagnose_code", "field_type": "string", "system_name": "target"},
        ]
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(data, f)
            path = f.name

        try:
            fields = parse_json(path)
            assert len(fields) == 2
            assert fields[0].field_name == "patient_id"
        finally:
            Path(path).unlink()

    def test_parse_json_object(self):
        data = {"fields": [
            {"field_name": "patient_id", "field_type": "string", "system_name": "source"},
        ]}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(data, f)
            path = f.name

        try:
            fields = parse_json(path)
            assert len(fields) == 1
        finally:
            Path(path).unlink()


class TestAutoDetection:
    def test_auto_detect_csv(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["field_name", "field_type", "system_name"])
            writer.writerow(["patient_id", "string", "source"])
            path = f.name

        try:
            fields = parse_field_definitions(path)
            assert len(fields) == 1
        finally:
            Path(path).unlink()

    def test_auto_detect_json(self):
        data = [{"field_name": "patient_id", "field_type": "string", "system_name": "source"}]
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(data, f)
            path = f.name

        try:
            fields = parse_field_definitions(path)
            assert len(fields) == 1
        finally:
            Path(path).unlink()

    def test_unsupported_format_raises(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("some data")
            path = f.name

        with pytest.raises(ValueError, match="不支持的文件格式"):
            parse_field_definitions(path)
        Path(path).unlink()