import csv, glob, hashlib, math, os, sys, numpy as np, soundfile as sf
Z, W = sys.argv[1], '/mnt/HDD/rime/endterm_work'
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8', newline='')))
ok = True
def check(name, cond, detail=''):
    global ok; ok &= bool(cond); print(('PASS' if cond else 'FAIL'), name, detail)
def wavset(d): return {os.path.relpath(f, d)[:-4] for f in glob.glob(d + '/**/*.wav', recursive=True)}
# Part 1 pairs
p = rd(f'{Z}/part1/pairs/part1_sampled_pairs.csv')
check('P1 pairs: 400 rows, 200 pipeline + 200 baseline', len(p) == 400 and sum(r['pipeline'] == 'pipeline' for r in p) == 200 and sum(r['pipeline'] == 'baseline' for r in p) == 200)
check('P1 pairs: every audio exists and matches audio_sha256', all(hashlib.sha256(open(f"{Z}/part1/pairs/{r['audio_path']}", 'rb').read()).hexdigest() == r['audio_sha256'] for r in p))
check('P1 pairs: no extra audio', len(glob.glob(f'{Z}/part1/pairs/audio/*/*.wav')) == 400)
# Pooled-ID named audio
ids1 = [r['pooled_id'] for r in rd(f'{W}/part1/sentences.csv')]
ids2 = [r['pooled_id'] for r in rd(f'{W}/part2/items.csv')]
ids3 = [r['pooled_id'] for r in rd(f'{W}/part3/replies.csv')]
for part, sub, ids in (('part1/voice', 'P1 voice', ids1), ('part2', 'P2', ids2), ('part3', 'P3', ids3)):
    for s in ('system', 'baseline'):
        got = wavset(f'{Z}/{part}/{s}')
        check(f'{sub} {s}: {len(got)} files named exactly <pooled_id>.wav = {len(ids)} inputs', got == set(ids))
# Audio quality, all WAVs
bad = []; srs = set(); n = 0
for f in sorted(glob.glob(f'{Z}/**/*.wav', recursive=True)):
    if '/pairs/' in f: continue
    a, sr = sf.read(f); n += 1; srs.add(sr)
    a = a if a.ndim == 1 else a.mean(1); dur = len(a) / sr
    rms = float(np.sqrt(np.mean(a ** 2))) if len(a) else 0
    if not np.isfinite(a).all() or dur < 1.0 or rms < 1e-3 or (np.abs(a) >= 0.999).mean() > 0.01:
        bad.append((os.path.relpath(f, Z), round(dur, 2), round(rms, 4)))
check(f'Audio: {n} generated WAVs readable, sample rates {sorted(srs)}', min(srs) >= 24000)
check('Audio: none empty/silent/<1 s/NaN/clipped', not bad, str(bad[:5]))
# Part 4
clips = {r['pooled_id']: r for r in rd(f'{W}/part4/clips.csv')}
for s in ('system', 'baseline'):
    path = f'{Z}/part4/{s}_scores.csv'
    hdr = open(path, encoding='utf-8').readline().strip()
    d = rd(path)
    check(f'P4 {s}: columns exactly clip_id,criterion,score,predicted_word', hdr == 'clip_id,criterion,score,predicted_word')
    keys = [(r['clip_id'], r['criterion']) for r in d]
    check(f'P4 {s}: {len(d)} rows = every clip x 3 criteria, no duplicates',
          len(keys) == len(set(keys)) == 3 * len(clips) and {k[0] for k in keys} == set(clips) and {k[1] for k in keys} == {'naturalness', 'pronunciation', 'speaker_similarity'})
    check(f'P4 {s}: clip_id is the pooled ID (team/item) everywhere', all('/' in r['clip_id'] and r['clip_id'] in clips for r in d))
    check(f'P4 {s}: every score numeric and finite', all(r['score'] != '' and math.isfinite(float(r['score'])) for r in d))
    mp_bad = [r['clip_id'] for r in d if clips[r['clip_id']]['target_word'] and r['predicted_word'] not in (clips[r['clip_id']]['target_word'], clips[r['clip_id']]['contrast'], 'unclear')]
    check(f'P4 {s}: minimal-pair predicted_word is target, contrast or unclear', not mp_bad, str(mp_bad[:3]))
    np_ = sum(1 for r in d if not clips[r['clip_id']]['target_word'] and r['predicted_word'] == '')
    print(f'INFO P4 {s}: non-minimal-pair rows with empty predicted_word: {np_}')
stray = [f for f in glob.glob(f'{Z}/**/*', recursive=True) if os.path.isfile(f) and not f.endswith(('.wav', '.csv'))]
check('No stray files (only .wav and .csv)', not stray, str(stray[:5]))
print('OVERALL', 'PASS' if ok else 'FAIL')
