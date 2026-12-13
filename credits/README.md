# Credits

Every public file or idea we study, measure against or build on is recorded here: its
author, where it came from, its SHA-256 and its license (CLAUDE.md, "Credit public work"
and "Licensed public work is our starting point"). The winners' Apache-2.0 release
needs this list, and the license decides what we may do with a file:

| License | What we may do |
|---|---|
| Apache-2.0 (what Kaggle gives a public notebook by default), MIT, BSD, CC0, CC-BY | build on it and submit it, credited here, once it is rebuilt as our own generator |
| none stated (a GitHub repo without a LICENSE file is all rights reserved) | study it and measure against it; do not copy it |
| anything else (GPL, CC-BY-SA, NC) | ask Jake |

One entry per file: `credits/<task>/<first 12 hex digits of the SHA-256>.md`. For
dfthcsos, where a candidate is a directory, the entry is named by the family hash that
`vqk verify dfthcsos` prints and lists each file's SHA-256. A source that is not a
circuit (a generator repository, a paper's code, a catalogue) gets
`credits/<task>/src-<short-name>.md` with the same fields.

```markdown
# <sha12> — <one line: what it is>

- **File**: `data/public/<task>/<sha12>.kmb`, <bytes> bytes
- **SHA-256**: `<64 hex digits>`
- **Author**: <name> (Kaggle `<handle>`)
- **Source**: <URL> (<notebook version or dataset version, date published>), retrieved <date>.
  Also in: <other URLs that carry the same bytes>
- **License**: <Apache-2.0, stated where> | none stated
- **Use**: studied and measured, reference only | built on by `gen/<task>/<name>.cc`
- **Measured**: Q <n>, Toffoli <n> per shot, cost <n>, <ratio>x the reference
  (rung <n>, ledger id <id>); the author claims <n>
- **What it is**: <the algorithm and the tricks, two or three lines>
```

The copy of the file itself stays in `data/public/` (git-ignored); the SHA-256 is what
ties this entry to it.
