"""Offline, non-mutating assessment of the supplied package. Outputs live here."""
import collections
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('NLPREP_ROOT', HERE.parent.parent / '分支复核_2026-11-24' / 'nlprep-2026-11'))
ENV = dict(os.environ, PYTHONUTF8='1', PYTHON=sys.executable)
ENV['PATH'] = r'C:\Program Files\Git\bin' + os.pathsep + ENV['PATH']
CASES = {
    'cross_sentence': r'''\begin{theorem}
Let $x\in\mathbb{R}$. If $x>0$, then $x^2>0$.
\end{theorem}''',
    'quantifier_each_exists': r'''\begin{theorem}
For every $x\in\mathbb{R}$, there exists $y\in\mathbb{R}$ such that $y>x$.
\end{theorem}''',
    'quantifier_exists_each': r'''\begin{theorem}
There exists $y\in\mathbb{R}$ such that for every $x\in\mathbb{R}$, $y>x$.
\end{theorem}''',
    'footnote_assumption': r'''\begin{theorem}
Let $x\in\mathbb{R}$.\footnote{Assume also $x>0$.}
Then $x^2>0$.
\end{theorem}''',
}

def read(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None

def summarize(out):
    sentences = [json.loads(s) for s in (out/'sentences.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
    forms = read(out/'formulas.json')
    forms = forms['formulas'] if isinstance(forms, dict) else forms
    lex = read(out/'paper_lexicon.json') or {}
    return {
        'sentences': [{k:s.get(k) for k in ('sid','text','unit','env','speech_act','formulas','section_scope','enclosing_units')} for s in sentences],
        'record_kinds': dict(collections.Counter(f.get('kind') for f in forms)),
        'formula_count_excluding_refs': sum(f.get('kind') != 'ref' for f in forms),
        'formulas': [{k:f.get(k) for k in ('id','expanded','role','top_relation','logical_relations','text_slots')} for f in forms],
        'notation_definitions': lex.get('notation_definitions'),
        'split_status': read(out/'split_status.json'),
        'issues_summary': {k:v for k,v in (read(out/'issues.json') or {}).items() if k in ('status','hard','pending','checks')},
        'files': sorted(p.name for p in out.iterdir() if p.is_file()),
        'content_blocks': read(out/'content_blocks.json'),
    }

def run(command, name):
    result = subprocess.run(command, cwd=ROOT, env=ENV, capture_output=True, encoding='utf-8', timeout=600)
    (HERE/'logs'/f'{name}.log').write_text(result.stdout+'\n'+result.stderr, encoding='utf-8')
    return {'command': list(map(str,command)), 'returncode': result.returncode}

def main():
    (HERE/'logs').mkdir(exist_ok=True)
    result = {'python':sys.version, 'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(), 'cases':{}}
    header = '\\documentclass{article}\n\\usepackage{amsmath,amssymb,amsthm}\n\\newtheorem{theorem}{Theorem}\n\\begin{document}\n'
    for name, body in CASES.items():
        folder = HERE/'cases'/name
        folder.mkdir(parents=True,exist_ok=True)
        source = folder/'input.tex'
        source.write_text(header+body+'\n\\end{document}\n', encoding='utf-8')
        out = folder/'out'
        command = [r'C:\Program Files\Git\bin\sh.exe',str(ROOT/'pipeline/scripts/run_pipeline.sh'),str(source),str(out),'--no-ask']
        item = run(command,name)
        if (out/'sentences.jsonl').exists():
            item.update(summarize(out))
        result['cases'][name] = item
        print(name, item['returncode'], flush=True)
    sample = HERE/'example_checked'
    shutil.copytree(ROOT/'out/example/2005.01702',sample,dirs_exist_ok=True)
    result['example'] = run([sys.executable,'-X','utf8',str(ROOT/'scripts/verify_output.py'),str(sample),'--strict'],'example_verify')
    result['example'].update(summarize(sample))
    replay = HERE/'example_replayed'
    shutil.copytree(ROOT/'out/example/2005.01702',replay,dirs_exist_ok=True)
    stats = read(replay/'normalize-stats.json') or {}
    command = [sys.executable,'-X','utf8',str(ROOT/'scripts/latex2nl.py'),str(replay/'normalized.tex'),
               '--canonical','-o',str(replay),'--issues',str(replay/'issues_latex2nl.json')]
    if stats.get('paper_id'):
        command.extend(['--paper-id',stats['paper_id']])
    result['example_replayed_split'] = run(command,'example_replayed_split')
    result['example_replayed'] = run([sys.executable,'-X','utf8',str(ROOT/'scripts/verify_output.py'),str(replay),'--strict'],'example_replayed_verify')
    result['example_replayed'].update(summarize(replay))
    result['code_sha256'] = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for base in ('scripts','pipeline/scripts') for p in (ROOT/base).glob('*.py')}
    (HERE/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('example',result['example']['returncode'],result['example']['record_kinds'],flush=True)

if __name__ == '__main__':
    main()
