import pytest
from guard import extract_json, repair, validate

SCHEMA = {"type": "object", "additionalProperties": False,
          "required": ["name", "age"],
          "properties": {"name": {"type": "string"},
                         "age": {"type": "integer"},
                         "tags": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                         "level": {"type": "number"},
                         "active": {"type": "boolean"},
                         "role": {"type": "string", "enum": ["a", "b"]}}}

def test_valid_passes():
    assert validate({"name": "x", "age": 3, "role": "a"}, SCHEMA) == []

def test_type_and_required_errors():
    errs = validate({"age": "three"}, SCHEMA)
    assert any("missing required" in e and "name" in e for e in errs)
    assert any("expected integer" in e for e in errs)

def test_bool_is_not_integer():
    assert validate({"name": "x", "age": True}, SCHEMA)

def test_enum_and_minitems_and_extra():
    errs = validate({"name": "x", "age": 1, "role": "z", "tags": [], "junk": 1}, SCHEMA)
    assert any("not in enum" in e for e in errs)
    assert any("at least 1 items" in e for e in errs)
    assert any("unexpected property" in e for e in errs)

def test_nested_path():
    sch = {"type": "object", "properties": {"a": {"type": "object", "properties": {"b": {"type": "integer"}}}}}
    assert validate({"a": {"b": "no"}}, sch) == ["$.a.b: expected integer, got str"]

def test_extract_from_markdown_fence():
    assert extract_json('text\n```json\n{"a": 1}\n```\nmore') == {"a": 1}

def test_extract_bare_and_none():
    assert extract_json('prefix [1, 2] suffix') == [1, 2]
    assert extract_json("no json here") is None

def test_repair_coerces_and_drops():
    data, fixes = repair({"name": "x", "age": "42", "extra": 9}, SCHEMA)
    assert data == {"name": "x", "age": 42} and validate(data, SCHEMA) == []
    assert any("coerced" in f for f in fixes) and any("dropped" in f for f in fixes)

def test_repair_fills_missing_required():
    data, _ = repair({"age": 5}, SCHEMA)
    assert data["name"] == "" and validate({"name": "", "age": 5}, SCHEMA) == []

def test_repair_leaves_unfixable():
    data, _ = repair({"name": "x", "age": "old"}, SCHEMA)
    assert validate(data, SCHEMA)
