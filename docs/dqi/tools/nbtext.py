#!/usr/bin/env python3
"""Print the text of a downloaded notebook (markdown cells, and the first lines of code cells).

Usage: .venv/bin/python -I docs/dqi/tools/nbtext.py <notebook.ipynb> [--code N] [--grep WORD]
The notebook is read as JSON data; nothing in it is executed.
"""
import json, sys

def main():
    nb = json.load(open(sys.argv[1], encoding='utf-8'))
    ncode = int(sys.argv[sys.argv.index('--code') + 1]) if '--code' in sys.argv else 0
    grep = sys.argv[sys.argv.index('--grep') + 1].lower() if '--grep' in sys.argv else None
    for c in nb.get('cells', []):
        src = ''.join(c.get('source', []))
        if c.get('cell_type') == 'markdown':
            if grep:
                for para in src.split('\n\n'):
                    if grep in para.lower():
                        print(para, '\n')
            else:
                print(src, '\n')
        elif ncode:
            print('--- code (%d chars) ---' % len(src))
            print('\n'.join(src.split('\n')[:ncode]), '\n')

main()
