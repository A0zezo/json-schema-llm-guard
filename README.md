# json-schema-llm-guard

Validate LLM JSON output against a JSON-Schema-style dict, extract JSON from prose or markdown fences, and deterministically repair the common failures (string numbers, string booleans, unexpected properties, missing required fields).

## Real output (python demo.py)

```
valid: True  errors: []
valid: False  errors: ['$.age: expected integer, got str', '$.vip: expected boolean, got str', '$.note: unexpected property']
  repair: ["dropped unexpected property 'note'", "coerced '27' to integer", "coerced 'true' to boolean"]
  after repair, valid: True  data: {'name': 'Omar', 'age': 27, 'tags': [], 'vip': True}
valid: False  errors: ['$.name: shorter than minLength 1', '$.age: expected integer, got str', '$.tags: expected array, got str']
  repair: []
  after repair, valid: False  data: {'name': '', 'age': 'unknown', 'tags': 'admin'}
no JSON found in text
```

## What the output shows

- Sample 2 is wrapped in a markdown fence and prose; extraction finds it, repair fixes all three violations.
- Sample 3 fails validation and repair cannot invent an age or fix an empty name: it stays invalid, correctly. Repair never fabricates content beyond empty defaults for missing required fields.
- Booleans are not accepted as integers (Python's isinstance would say they are).

## Honest limits

- A focused subset of JSON Schema: type, required, properties, additionalProperties, items, minItems, enum, minLength. No anyOf/oneOf, pattern, or numeric ranges.
- extract_json takes the first parseable brace span; deeply malformed output yields None.

## Run

```
pip install -r requirements.txt
python demo.py
python -m pytest -q   # 10 tests
```
