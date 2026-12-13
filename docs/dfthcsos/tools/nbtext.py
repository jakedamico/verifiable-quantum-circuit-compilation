"""Print a downloaded notebook's cells as text (data only; nothing is executed).
Run: .venv/bin/python -I docs/dfthcsos/tools/nbtext.py <file.ipynb> [md|code|all] [max chars per cell]"""
import json, sys
nb = json.load(open(sys.argv[1], encoding='utf-8'))
mode = sys.argv[2] if len(sys.argv) > 2 else 'md'
cap = int(sys.argv[3]) if len(sys.argv) > 3 else 6000
for i, c in enumerate(nb.get('cells', [])):
    kind = c.get('cell_type')
    if mode != 'all' and ((mode == 'md') != (kind == 'markdown')):
        continue
    src = ''.join(c.get('source', []))
    print(f'--- cell {i} [{kind}] {len(src)} chars')
    print(src[:cap])
