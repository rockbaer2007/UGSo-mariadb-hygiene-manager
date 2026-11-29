"""Stage a new local App folder; never overwrite an existing installation."""
from pathlib import Path
import hashlib
import shutil

ROOT=Path(__file__).resolve().parents[1]


def stage(target):
    source=ROOT/'ugso_mariadb_hygiene'
    target=Path(target)
    if target.exists():raise RuntimeError('Target exists; refusing to overwrite existing files')
    files=[p for p in source.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.pyc','.bak']]
    target.mkdir(parents=True)
    for path in files:
        output=target/path.relative_to(source)
        output.parent.mkdir(parents=True,exist_ok=True)
        data=path.read_bytes()
        if path.suffix=='.sh' or path.name=='Dockerfile':data=data.replace(b'\r\n',b'\n')
        output.write_bytes(data)
        if hashlib.sha256(data).digest()!=hashlib.sha256(output.read_bytes()).digest():raise RuntimeError('Copy verification failed')
    print(f'Verified {len(files)} staged files; Linux scripts use LF; existing folders untouched.')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('target');stage(p.parse_args().target)
