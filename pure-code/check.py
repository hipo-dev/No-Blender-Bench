"""Verify the Pure Code extension and recompute the paper tables without running submissions."""
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parent
AXES = ('use', 'realism', 'adherence')
ROUTES = ('pure', 'v16', 'blender')


def rows(name):
    with (ROOT / (name + '.csv')).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def sha(buf):
    return hashlib.sha256(buf).hexdigest()


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def close(x, y):
    if not math.isclose(float(x), float(y), rel_tol=1e-9, abs_tol=1e-7):
        raise ValueError((x, y))


def summarize(data, prefix):
    for r in rows(prefix + 'summary'):
        group = r['subset']
        keys = [k for k, d in data.items() if group in
                ('all', d['pure']['category'], 'pilot' if d['pure']['pilot'] == '1' else 'extension')]
        matched = [k for k in keys if all(d['delivered'] == '1' for d in data[k].values())]
        route = r['route']
        all_rows = [data[k][route] for k in keys]
        n = sum(int(x['delivered']) for x in all_rows)
        times = [float(data[k][route]['serial_s']) for k in matched]
        total = sum(float(x['projected_usd']) for x in all_rows)
        for key, value in dict(attempts=len(keys), delivered=n, matched=len(matched),
                               time=statistics.mean(times), median=statistics.median(times),
                               total=total, usd_per_delivery=total/n,
                               time_per_delivery=sum(float(x['serial_s']) for x in all_rows)/n,
                               pure_faster=sum(float(data[k]['pure']['serial_s']) < t
                                               for k, t in zip(matched, times))).items():
            close(r[key], value)
        for field, metric in [('author_s','write'), ('execution_s','execute'), ('projected_usd','cost')]:
            close(r[metric], statistics.mean(float(data[k][route][field]) for k in matched))
        for field, metric in [('token_usd','tokens_usd'), ('cpu_usd','cpu_usd')]:
            close(r[metric], sum(float(x[field]) for x in all_rows))
        if group == 'all':
            print(prefix or 'primary', route, n, 'delivered, matched', len(matched),
                  'mean seconds', round(statistics.mean(times), 3), 'USD/delivery', round(total/n, 4))


def judge(data, programs, prefix):
    panel = sorted(k for k in data if programs[k]['panel'] == '1'
                   and all(d['delivered'] == '1' for d in data[k].values()))
    assert len(panel) == (135 if prefix else 133)
    template = (ROOT / 'judge.txt').read_text(encoding='utf8')
    votes, sheets = {}, {}
    for r in rows('reviews'):
        if not prefix and r['cohort'] != 'primary':
            continue
        k, ref, side = r['task'], r['reference'], r['pure_side']
        assert k in panel and side in ('A', 'B') and ref in ROUTES[1:]
        prompt = template.replace('{order}', 'A, B').replace(
            '{quoted English brief}', json.dumps(programs[k]['prompt'], ensure_ascii=False))
        assert sha(prompt.encode()) == r['prompt_sha256']
        for letter in ('A', 'B'):
            movie = data[k]['pure' if side == letter else ref]['movie_sha256']
            sheet = r[letter.lower() + '_sha256']
            assert sheets.setdefault(movie, sheet) == sheet
        assert (k, ref, side) not in votes
        votes[k, ref, side] = ''.join('P' if r[x] == side else 'R' if r[x] in ('A','B')
                                       else r[x] for x in AXES)
    assert len(votes) == 4 * len(panel)
    pairs = rows(prefix + 'blind')
    assert len(pairs) == len(set((r['task'],r['reference']) for r in pairs)) == 2 * len(panel)
    for r in pairs:
        for i, axis in enumerate(AXES):
            assert r[axis] == ''.join(votes[r['task'], r['reference'], s][i] for s in 'AB')
    for r in rows(prefix + 'preferences'):
        axis = r['axis']
        values = [x[axis] for x in sorted(pairs, key=lambda p:p['task'])
                  if x['reference'] == r['reference'] and 'U' not in x[axis]]
        scores = np.array([statistics.mean({'P':1., 'R':0., 'T':.5}[c] for c in v) for v in values])
        rng = np.random.default_rng(1700 + AXES.index(axis))
        lo, hi = np.quantile(rng.choice(scores, (10000,len(scores))).mean(axis=1), [.025,.975])
        for key, val in dict(valid=len(values), unavailable=len(panel)-len(values), score=scores.mean(),
                             pure=values.count('PP'), ref=values.count('RR'), tie=values.count('TT'),
                             changed=sum(a!=b for a,b in values), lo=lo, hi=hi).items():
            close(val, r[key])
        print(r['reference'], axis, round(scores.mean(),4), '95% CI', round(lo,4), round(hi,4))


def main(paths):
    if not __debug__:
        raise RuntimeError('Checks require Python without -O')
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        checksum, name = line.split('  ', 1)
        assert digest(ROOT/name) == checksum, name
    programs = {r['task']:r for r in rows('programs')}
    assert set(programs) == {f'F{i:03}' for i in range(1,1001)}
    assert sum(int(p['panel']) for p in programs.values()) == 150
    header = (ROOT/'instruction.txt').read_bytes()
    with zipfile.ZipFile(ROOT/'programs.zip') as z:
        assert len(z.namelist()) == 1000
        for k,p in programs.items():
            assert sha(z.read(p['member'])) == p['sha256']
            assert sha(header+p['prompt'].encode()) == p['prompt_sha256']
    data = {k:{} for k in programs}
    videos = {}
    for prefix in ('', 'sensitivity-'):
        changes = rows('sensitivity' if prefix else 'attempts')
        assert len(changes) == (21 if prefix else 3000)
        for r in changes:
            k, a = r['task'], r['route']
            if prefix:
                assert a == 'pure' and data[k][a]['delivered']=='0'
            else:
                assert a in ROUTES and a not in data[k]
            data[k][a] = r
            x,c,o = [int(r[f]) for f in ('input_tokens','cached_input_tokens','output_tokens')]
            close(r['token_usd'], (8*(x-c)+.4*c+40*o)/1e6)
            close(r['cpu_usd'], 2.856*float(r['execution_s'])/3600)
            close(r['projected_usd'], float(r['token_usd'])+float(r['cpu_usd']))
            close(r['serial_s'], float(r['execution_s'])+float(r['author_s']))
            assert bool(r['movie_sha256']) == bool(int(r['delivered']))
            if a == 'pure':
                assert r['program_sha256'] == programs[k]['sha256']
                if r['movie_sha256']:
                    videos[k] = ('recheck' if prefix else 'primary', r['movie_sha256'])
        summarize(data, prefix)
        judge(data, programs, prefix)
    movies = rows('videos')
    assert len(movies)==935 and videos == {r['task']:(r['cohort'],r['sha256']) for r in movies}
    archives = {r['file']:r for r in rows('archives')}
    assert set(archives)=={r['archive'] for r in movies}
    for path in map(Path, paths):
        a = archives[path.name]
        assert digest(path)==a['sha256'] and path.stat().st_size==int(a['bytes'])
        members = [r for r in movies if r['archive']==path.name]
        with zipfile.ZipFile(path) as z:
            assert z.namelist()==[r['member'] for r in members] and len(members)==int(a['videos'])
            for r in members:
                assert sha(z.read(r['member']))==r['sha256']
    print('Verified tables, program sources and', len(paths), 'video archives.')


if __name__ == '__main__':
    main(sys.argv[1:])
