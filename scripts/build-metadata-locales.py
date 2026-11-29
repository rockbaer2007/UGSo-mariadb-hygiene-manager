"""Generate translated HA metadata from reviewed local UI bundles; no network."""
import json
from pathlib import Path
import re
import yaml

ROOT=Path(__file__).resolve().parents[1]
STATIC=ROOT/'ugso_mariadb_hygiene/app/static/i18n'


def main():
    app=ROOT/'ugso_mariadb_hygiene/translations'
    integration=ROOT/'custom_components/ugso_mariadb_hygiene'
    de=yaml.safe_load((app/'de.yaml').read_text(encoding='utf-8'))
    original=json.loads((integration/'translations/de.json').read_text(encoding='utf-8'))
    for locale in ['en','fr']:
        catalog=json.loads((STATIC/f'{locale}.json').read_text(encoding='utf-8'))
        def translate(value):
            if isinstance(value,dict):return {k:translate(v) for k,v in value.items()}
            if isinstance(value,list):return [translate(v) for v in value]
            if isinstance(value,str):
                return catalog.get(re.sub(r'\s+',' ',value).strip(),value)
            return value
        (app/f'{locale}.yaml').write_text(yaml.safe_dump(translate(de),allow_unicode=True,sort_keys=False),encoding='utf-8')
        result=json.dumps(translate(original),ensure_ascii=False,indent=2)+'\n'
        (integration/'translations'/f'{locale}.json').write_text(result,encoding='utf-8')
        if locale=='en':(integration/'strings.json').write_text(result,encoding='utf-8')


if __name__=='__main__':main()
