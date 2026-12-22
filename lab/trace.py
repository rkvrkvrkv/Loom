import os, re, sys, json, subprocess, tempfile
from pathlib import Path

R = 'surface atlas layers spare reqSingle reqMask reuseSingle reuseMask bytesReclaimed childChecks kept childrenReturned childBytes rasters'.split()
S = 'surface footprint frame imageEstimate cachedPixels loopEstimate preparedCount preparedEstimate convertingEstimate framePacket'.split()

def parse(log):
    gpu = {}
    rows = []
    for line in log.splitlines():
        match = re.search(r'GPUI_(RUST|SWIFT) ([0-9 ]+)', line)
        if not match:
            continue
        rust = match[1] == 'RUST'
        fields = R if rust else S
        raw = list(map(int, match[2].split()))
        if len(raw) != len(fields):
            raise ValueError(line)
        d = dict(zip(fields, raw))
        k = d['surface']
        if rust:
            gpu[k] = d
        elif k in gpu:
            rows.append({**gpu.pop(k), **d})
    return rows

def report(name, rows):
    print(json.dumps({'scene':name, 'samples':len(rows),
        'atLargestSample':max(rows, key=lambda a:a['footprint']),
        'maxima':{k:max(r[k] for r in rows) for k in rows[0]}}),flush=True)

if __name__ == '__main__':
    if sys.argv[1] == 'test':
        sample = parse('GPUI_RUST 3 12 23 9 10 5 4 2 300 4 2 100 900 60\nGPUI_SWIFT 3 987 42 100 23 4 6 99 10 8\n')
        assert len(sample)==1 and sample[0]['preparedEstimate']==99 and sample[0]['reuseMask']==2
        report('fixture',sample)
        sys.exit(0)
    root = Path(os.environ['RUNNER_TEMP'])
    print('DIAGNOSTICS ONLY. Bytes, not MB. Source and prepared pixels are size estimates and can overlap other categories. Reclaimed and returned bytes are cumulative traffic per surface. Includes warmup. No Arena scores.')
    problems = []
    for name in sys.argv[2:]:
        cmd=[sys.argv[1],'--backend','gpui','--scenario',name,'--runs','1','--frames','240','--json',str(root/(name+'.json'))]
        p=subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=360)
        rows=parse(p.stdout)
        if p.returncode or not rows:
            print(name, 'exit',p.returncode,'samples',len(rows),p.stdout[-2200:],flush=True)
            problems.append(name)
        else:
            report(name, rows)
            print('series', name, json.dumps([R+S[1:]]+[[row[k] for k in R+S[1:]] for row in rows],separators=(',',':')),flush=True)
    if problems:
        sys.exit('Incomplete profiling for ' + ', '.join(problems))
