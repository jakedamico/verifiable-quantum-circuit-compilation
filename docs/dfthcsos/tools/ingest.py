"""Copy one public dfthcsos candidate (a directory with angle_k_*.kmb and submission.npz) into
data/public/dfthcsos/<id12>/ and record where it came from in data/public/dfthcsos/_sources.tsv.

The candidate id is the SHA-256 of the text "<file name>\t<file sha256>\n" over all files, sorted by
name. It covers the factorization, which `vqk verify dfthcsos`'s family_sha256 does not (that one
hashes the loader circuits only), and it is the same definition the public catalogue
manwithacat/vqcc-apache-public-circuits uses, so ids match its `sha12` column.

Files are only hashed and copied, never parsed or executed.
Run: .venv/bin/python -I docs/dfthcsos/tools/ingest.py --src DIR --url URL --inner PATH --version V
       --author A --license L --date D
"""
import argparse, hashlib, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
DEST = ROOT / 'data' / 'public' / 'dfthcsos'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def candidate_files(src):
    files = [p for p in src.iterdir() if re.fullmatch(r'angle_k_\d+\.kmb', p.name) or p.name == 'submission.npz']
    names = {p.name for p in files}
    n = len(files) - 1
    if 'submission.npz' not in names or n < 1 or any(f'angle_k_{k}.kmb' not in names for k in range(n)):
        raise SystemExit(f'{src}: not a complete dfthcsos candidate ({sorted(names)})')
    return sorted(files, key=lambda p: p.name)


def candidate_id(files):
    return hashlib.sha256(''.join(f'{p.name}\t{sha(p)}\n' for p in files).encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    for a in ('src', 'url', 'inner', 'version', 'author', 'license', 'date'):
        ap.add_argument('--' + a, required=True)
    args = ap.parse_args()
    files = candidate_files(pathlib.Path(args.src))
    cid = candidate_id(files)
    out = DEST / cid[:12]
    if not out.exists():
        out.mkdir(parents=True)
        for p in files:
            shutil.copyfile(p, out / p.name)
            (out / p.name).chmod(0o444)
    elif candidate_id(candidate_files(out)) != cid:
        raise SystemExit(f'{out} exists with other contents')
    line = '\t'.join([cid, args.url, args.inner, args.version, args.author, args.license, args.date])
    src_file = DEST / '_sources.tsv'
    old = src_file.read_text(encoding='utf-8').splitlines() if src_file.exists() else []
    if line not in old:
        with open(src_file, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    print(cid[:12])


if __name__ == '__main__':
    main()
