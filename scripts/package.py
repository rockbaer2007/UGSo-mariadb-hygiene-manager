"""Create a local review ZIP, excluding environments, test data and credentials."""
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def package(destination):
    destination=Path(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    files=[]
    for name in ['ugso_mariadb_hygiene','custom_components','docs']:
        files.extend(p for p in (ROOT/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.pyc','.bak'])
    files += [ROOT/name for name in ['README.md','README.de.md','LICENSE','CHANGELOG.md','ROADMAP.md','repository.yaml','hacs.json']]
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            name='UGSo-mariadb-hygiene-manager/'+path.relative_to(ROOT).as_posix()
            if path.suffix=='.sh' or path.name=='Dockerfile':
                archive.writestr(name,path.read_bytes().replace(b'\r\n',b'\n'))
            else:
                archive.write(path,name)
    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
        assert not any('/.local-test/' in n or '/.venv/' in n or n.endswith('options.json') for n in archive.namelist())
    print(f'{destination}: {len(files)} files, {destination.stat().st_size} bytes, CRC checked')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('destination');package(p.parse_args().destination)
