"""Validate LLM JSON output against a schema, with deterministic repair of common failures."""
from __future__ import annotations
import json, re

TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


def validate(data, schema: dict, path: str = "$") -> list[str]:
    """Returns a list of human-readable violations (empty = valid)."""
    errs = []
    t = schema.get("type")
    if t:
        py = TYPES[t]
        if t == "integer" and isinstance(data, bool):
            errs.append(f"{path}: expected integer, got boolean")
        elif t == "number" and isinstance(data, bool):
            errs.append(f"{path}: expected number, got boolean")
        elif not isinstance(data, py):
            errs.append(f"{path}: expected {t}, got {type(data).__name__}")
            return errs
    if t == "object":
        for req in schema.get("required", []):
            if req not in data:
                errs.append(f"{path}.{req}: missing required property")
        props = schema.get("properties", {})
        for k, sub in props.items():
            if k in data:
                errs += validate(data[k], sub, f"{path}.{k}")
        if schema.get("additionalProperties") is False:
            extra = set(data) - set(props)
            for e in sorted(extra):
                errs.append(f"{path}.{e}: unexpected property")
    if t == "array":
        if "minItems" in schema and len(data) < schema["minItems"]:
            errs.append(f"{path}: expected at least {schema['minItems']} items, got {len(data)}")
        if "items" in schema:
            for i, item in enumerate(data):
                errs += validate(item, schema["items"], f"{path}[{i}]")
    if "enum" in schema and data not in schema["enum"]:
        errs.append(f"{path}: {data!r} not in enum {schema['enum']}")
    if t == "string":
        if "minLength" in schema and len(data) < schema["minLength"]:
            errs.append(f"{path}: shorter than minLength {schema['minLength']}")
    return errs


def extract_json(text: str):
    """Pull the first JSON object/array out of prose or markdown fences. None if none parses."""
    for m in re.finditer(r"```(?:json)?\s*(.*?)\s*```", text, re.S):
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    for start, end in (("{", "}"), ("[", "]")):
        i, j = text.find(start), text.rfind(end)
        if 0 <= i < j:
            try:
                return json.loads(text[i:j + 1])
            except json.JSONDecodeError:
                pass
    return None


def repair(data, schema: dict):
    """Deterministic fixes: coerce scalar types, drop unexpected props, fill required defaults."""
    if not isinstance(data, (dict, list)):
        return data, ["not a JSON object/array"]
    fixes = []
    def coerce(d, sch):
        t = sch.get("type")
        if t == "integer" and isinstance(d, str) and re.fullmatch(r"-?\d+", d.strip()):
            fixes.append(f"coerced {d!r} to integer"); return int(d)
        if t == "number" and isinstance(d, str):
            try:
                fixes.append(f"coerced {d!r} to number"); return float(d)
            except ValueError:
                return d
        if t == "boolean" and isinstance(d, str) and d.lower() in ("true", "false"):
            fixes.append(f"coerced {d!r} to boolean"); return d.lower() == "true"
        if t == "string" and isinstance(d, (int, float)) and not isinstance(d, bool):
            fixes.append(f"coerced {d!r} to string"); return str(d)
        if t == "object" and isinstance(d, dict):
            return repair_obj(d, sch)
        if t == "array" and isinstance(d, list) and "items" in sch:
            return [coerce(x, sch["items"]) for x in d]
        return d
    def repair_obj(d, sch):
        props = sch.get("properties", {})
        if sch.get("additionalProperties") is False:
            for k in sorted(set(d) - set(props)):
                fixes.append(f"dropped unexpected property {k!r}"); d.pop(k)
        for req in sch.get("required", []):
            if req not in d and req in props:
                d[req] = [] if props[req].get("type") == "array" else {} if props[req].get("type") == "object" else ""
                fixes.append(f"filled missing required {req!r} with empty default")
        for k, sub in props.items():
            if k in d:
                d[k] = coerce(d[k], sub)
        return d
    if schema.get("type") == "object" and isinstance(data, dict):
        data = repair_obj(dict(data), schema)
    return data, fixes
