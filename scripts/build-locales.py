"""Optional authoring utility for public upstream UI strings, never runtime data.

Produces local DE/EN/FR bundles. Machine-assisted EN/FR drafts require review;
the application itself never contacts a translation service.
"""
import concurrent.futures
import html
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT/'ugso_mariadb_hygiene/app/static'


def translate(job):
    locale, batch = job
    cache = ROOT/'.local-test/translations'
    cache.mkdir(parents=True, exist_ok=True)
    saved = cache / (locale + '-' + hashlib.sha256(json.dumps(batch).encode()).hexdigest() + '.json')
    if saved.exists():
        return locale, json.loads(saved.read_text(encoding='utf-8'))
    variables = {}
    def protect(match):
        key = f'UGSOVAR{len(variables):05d}'
        variables[key] = match[0]
        return key
    masked = [re.sub(r'\{[A-Za-z_][A-Za-z0-9_]*\}', protect, s) for s in batch]
    def restore(value):
        for key,original in variables.items():
            value = re.sub(re.escape(key), lambda _:original, value, flags=re.I)
        return value
    payload = '\n'.join(f'UGSOTR{i:04d}: {s}' for i, s in enumerate(masked))
    query = urllib.parse.urlencode(dict(client='gtx', sl='de', tl=locale, dt='t', q=payload))
    for attempt in range(3):
        try:
            with urllib.request.urlopen('https://translate.googleapis.com/translate_a/single?' + query, timeout=30) as r:
                data = json.load(r)
            text = ''.join(x[0] for x in data[0])
            pieces = re.split(r'UGSOTR\s*(\d+)\s*[:：]?', text, flags=re.I)
            result = {int(pieces[i]): pieces[i+1].strip() for i in range(1,len(pieces),2)}
            if set(result) != set(range(len(batch))):
                raise ValueError('Translation markers changed')
            output = dict(zip(batch,(restore(result[i]) for i in range(len(batch)))))
            saved.write_text(json.dumps(output,ensure_ascii=False),encoding='utf-8')
            return locale, output
        except Exception:
            if attempt == 2:
                if len(batch) == 1:
                    query = urllib.parse.urlencode(dict(client='gtx',sl='de',tl=locale,dt='t',q=masked[0]))
                    with urllib.request.urlopen('https://translate.googleapis.com/translate_a/single?' + query,timeout=30) as r:
                        data = json.load(r)
                    return locale, {batch[0]:restore(''.join(x[0] for x in data[0]))}
                combined = {}
                for value in batch:
                    _, part = translate((locale,[value])); combined.update(part)
                saved.write_text(json.dumps(combined,ensure_ascii=False),encoding='utf-8')
                return locale, combined
            time.sleep(2 + attempt)


def main():
    source = sorted(set(html.unescape(s) for s in json.loads((STATIC/'i18n-source.json').read_text(encoding='utf-8'))))
    jobs=[]
    out = {'de':dict(zip(source,source))}
    for locale in ['en','fr']:
        old_path=STATIC/'i18n'/f'{locale}.json'
        old=json.loads(old_path.read_text(encoding='utf-8')) if old_path.exists() else {}
        out[locale]={key:old[key] for key in source if key in old}
        batches, batch, size = [], [], 0
        for s in source:
            if s in out[locale]:continue
            if batch and size + len(s) > 2300:
                batches.append(batch); batch, size = [], 0
            batch.append(s); size += len(s) + 10
        if batch:batches.append(batch)
        jobs.extend((locale,batch) for batch in batches)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for n,(locale,result) in enumerate(pool.map(translate,jobs)):
            out[locale].update(result)
            if n % 10 == 0: print(f'{n+1}/{len(jobs)} translation batches',flush=True)
    overrides=json.loads((ROOT/'scripts/locale-overrides.json').read_text(encoding='utf-8'))
    for locale,values in overrides.items():
        for key,value in values.items():
            out['de'].setdefault(key,key)
            out[locale][key]=value
            for other in ['en','fr']:
                if key not in out[other]:
                    _,translated=translate((other,[key]));out[other].update(translated)
    for locale,data in out.items():
        path=STATIC/'i18n'/f'{locale}.json';path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Generated {len(source)} keys per locale. Review before publishing.')


if __name__ == '__main__': main()
