from pathlib import Path
import subprocess as sp
import os
os.chdir(Path(__file__).parent)
def read(file):
    path='Devkit/gpui/src/'+file+'.rs'
    if build=='head': return sp.check_output(['git','-C','..','show',os.environ['BASE']+':'+path],text=True)
    return Path('..',path).read_text()
def part(src, start, end):
    return src[src.index(start):src.index(end,src.index(start)+1)]
for build in ('head','work'):
    cache=read('v2/paint/cache')
    groups=read('v2/paint/groups')
    probe=Path('probe.in').read_text().replace('##budget',read('budget')).replace('##cache',cache).replace('##geometry',part(groups,'fn cover(','fn path_bounds(')+part(groups,'fn measure(','fn apply(')).replace('##groups',part(groups,'    fn raster(','    #[allow(clippy::too_many_arguments)]\n    fn composite('))
    file='probe_'+build
    Path(file+'.rs').write_text(probe)
    sp.run(['rustc','--edition=2024','--cfg',build,file+'.rs','-o',file],check=True)
    print('Base' if build=='head' else 'Candidate',flush=True)
    sp.run(['./'+file],check=True)

