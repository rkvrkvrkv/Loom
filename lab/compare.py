import os,subprocess,sys,resource,statistics as st,math,json
from pathlib import Path
out=[]
for case in [(8,12,2,'first'),(8,12,2,'last'),(8,12,0,'last'),(8,12,2,'hold'),(8,12,12,'last')]:
    rows={}
    for side in ['base','head','head','base','head','base','base','head']*2:
        proc=subprocess.Popen(['./'+side,*map(str,case)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        pid,status,usage=os.wait4(proc.pid,0)
        proc.returncode=os.waitstatus_to_exitcode(status)
        a,b=proc.communicate()
        assert proc.returncode==0,(a,b)
        ls=a.decode().split()
        d={k:int(v) for k,v in zip(ls[::2],ls[1::2])}
        d['rss_peak']=usage.ru_maxrss
        d['cpu_us']=int((usage.ru_utime+usage.ru_stime)*1e6)
        for k,v in d.items():rows.setdefault(k,{}).setdefault(side,[]).append(v)
    print(case,flush=True)
    for k,data in rows.items():
        a,b=map(st.median,[data['base'],data['head']])
        print(k,a,b,f'{(1-b/a)*100:.2f}%' if a else '',flush=True)
    out.append((case,rows))
Path('experimental.json').write_text(json.dumps(out,indent=2))
