import hashlib, json, os, pathlib, statistics, subprocess
P = pathlib.Path
temp = P(os.environ['RUNNER_TEMP'])
roots = {'A': temp/os.environ['BASE'], 'B': temp/os.environ['CANDIDATE']}
arena = roots['A'] / 'tools/arena/arena'
scenes = ['chat-emoji-wall', 'chatlist-animated-rows']
eligible = False
for scene in scenes:
    results = []
    pictures = []
    for i, side in enumerate('ABBA'):
        path = temp/f'{scene}-{i}.json'
        shots = temp/f'{scene}-shots-{i}'
        subprocess.run([arena,'run','--root',roots[side],'--backend','gpui','--runs','2','--json',path,'--snapshots',shots,scene],check=True)
        data = json.loads(path.read_text())
        print(side,i,json.dumps(data),flush=True)
        hashes = {str(f.relative_to(shots)):hashlib.sha256(f.read_bytes()).hexdigest() for f in shots.rglob('*.png')}
        print('snapshot hashes',side,i,hashes,flush=True)
        pictures.append(hashes)
        tracks = data['benches'][scene]['tracks']
        results.append([statistics.median(tracks[key][field][0]) for key,field in [('memory','batches'),('time','p95'),('time','batches')]])
    print('paired medians (MB, p95 ms, mean ms)', scene, results)
    gains = [1-results[j][0]/results[i][0] for i,j in [(0,1),(3,2)]]
    print('screen only, fractional peak changes',scene,gains,flush=True)
    print('strict snapshot match',scene,bool(pictures[0]) and all(x==pictures[0] for x in pictures),flush=True)
    eligible |= min(gains) > 0 and statistics.mean(gains) >= .02
with open(os.environ['GITHUB_OUTPUT'],'a') as out:
    print('duel='+str(eligible).lower(),file=out)
