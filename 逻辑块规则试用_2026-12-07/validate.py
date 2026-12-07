"""Validate v0.7.1 records and source preservation; no semantic validation."""
from pathlib import Path
from collections import Counter
import json
import hashlib

BASE = Path(__file__).resolve().parent

def cover(text, parts):
    pos = 0
    for part in parts:
        if not part:
            continue
        while pos < len(text) and text[pos].isspace():
            pos += 1
        assert text.startswith(part, pos), f'Coverage mismatch at {pos}: {part[:60]!r}'
        pos += len(part)
    assert not text[pos:].strip(), f'Uncovered suffix: {text[pos:pos+60]!r}'

def validate(row, source):
    assert set(row) == {'id', 'sentences', 'issues'}
    assert row['id'] == source['id']
    cover(source['text'], [s['text'] for s in row['sentences']])
    ids, count, roles = set(), 0, Counter()
    for n, sentence in enumerate(row['sentences'], 1):
        assert set(sentence) == {'id', 'text', 'prefix', 'blocks'}
        assert sentence['id'] == f's{n}'
        ids.add(sentence['id'])
        cover(sentence['text'], [sentence['prefix']] + [b['text'] for b in sentence['blocks']])
        local = {}
        for block in sentence['blocks']:
            count += 1
            assert set(block) == {'id', 'role', 'text', 'subject_from', 'explanations'}
            assert block['id'] == f'b{count}'
            assert block['text']
            assert block['role'] in {'declaration', 'condition', 'conclusion', 'undetermined'}
            if block['subject_from'] is not None:
                assert local[block['subject_from']]['role'] == 'declaration'
            local[block['id']] = block
            ids.add(block['id'])
            cursor = 0
            for phrase in block['explanations']:
                assert phrase
                at = block['text'].find(phrase, cursor)
                assert at >= 0
                cursor = at + len(phrase)
            if block['role'] == 'undetermined':
                assert any(x['at'] == block['id'] for x in row['issues'])
            roles[block['role']] += 1
    for issue in row['issues']:
        assert set(issue) == {'at', 'detail'}
        assert issue['at'] in ids and issue['detail']
    return {'id': row['id'], 'passed': True, 'sentences': len(row['sentences']), 'blocks': count, 'roles': dict(roles)}

def main():
    source = [json.loads(x) for x in (BASE/'source.jsonl').read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    rows = json.loads((BASE/'outputs.json').read_text(encoding='utf-8'))
    assert [x['id'] for x in rows] == [x['id'] for x in source]
    result = [validate(row, original) for row, original in zip(rows, source)]
    # Controlled negative check: dropping a source character must fail coverage.
    try:
        cover('If P, then Q.', ['If P,', 'then Q'])
    except AssertionError:
        pass
    else:
        raise AssertionError('Coverage negative control failed')
    manifest = json.loads((BASE/'manifest.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((BASE/'source.jsonl').read_bytes()).hexdigest() == manifest['source_sha256']
    assert hashlib.sha256((BASE/'rules_v0.7.1.md').read_bytes()).hexdigest() == manifest['rules_sha256']
    summary = {'validation_scope': 'schema, exact source coverage except separator whitespace, ids, explanation inclusion, references; NOT role correctness, logical completeness or model stability', 'all_passed': True, 'total_sentences': sum(r['sentences'] for r in result), 'total_blocks': sum(r['blocks'] for r in result), 'cases': result}
    (BASE/'validation.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
