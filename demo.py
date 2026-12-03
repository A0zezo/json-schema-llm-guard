from guard import extract_json, repair, validate

SCHEMA = {"type": "object", "additionalProperties": False,
          "required": ["name", "age", "tags"],
          "properties": {"name": {"type": "string", "minLength": 1},
                         "age": {"type": "integer"},
                         "tags": {"type": "array", "items": {"type": "string"}},
                         "vip": {"type": "boolean"}}}

samples = [
    '{"name": "Sara", "age": 31, "tags": ["admin"], "vip": false}',
    'Sure! Here you go:\n```json\n{"name": "Omar", "age": "27", "tags": [], "vip": "true", "note": "new"}\n```',
    '{"name": "", "age": "unknown", "tags": "admin"}',
    'I cannot produce JSON for this request.',
]
for s in samples:
    data = extract_json(s)
    if data is None:
        print("no JSON found in text"); continue
    errs = validate(data, SCHEMA)
    print(f"valid: {not errs}  errors: {errs}")
    if errs:
        fixed, fixes = repair(data, SCHEMA)
        print(f"  repair: {fixes}")
        print(f"  after repair, valid: {not validate(fixed, SCHEMA)}  data: {fixed}")
