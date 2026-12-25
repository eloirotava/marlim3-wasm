"""Transiente longo: o nativo contra ele mesmo com a pressão do separador alterada em 1e-12, contra o corrigido e contra
o wasm. Em 14 h simuladas o arredondamento se amplifica nas paradas; o wasm tem de ficar, em média, a menos de 1%."""
import json,pathlib,subprocess,sys,re
caso=pathlib.Path('casos',sys.argv[1]).resolve()
def le(p):
    t={}
    for l in open(p,errors='replace'):
        c=[x.strip() for x in l.split(';')]
        try: v=[float(x) for x in c if x]
        except ValueError:
            if len(c)>2: t['h']=c
            continue
        if len(v)>2: t.setdefault('v',[]).append(v)
    return t
m=caso/'modelo.mr3'; orig=m.read_text('utf-8')
def pert(x):
    d=json.loads(orig); s=d.get('separador') or d['separator']
    k='pressao' if 'pressao' in s else 'pressure'; s[k]=[v*(1+x) for v in s[k]]; return json.dumps(d,ensure_ascii=False)
procs={}; saidas={}
base=caso.parent.parent
for nome,exe,x in(('nativo','nativo',0),('perturbado','nativo',1e-12),('corrigido','nativo-corrigido',0),('wasm',None,0)):
    c=base/'ctl'/nome; subprocess.run(['cp','-r',str(caso),str(c)],check=True); s=base/'sai'/nome; s.mkdir(parents=True)
    if x: (c/'modelo.mr3').write_text(pert(x),'utf-8')
    modo=(c/'modo').read_text().strip()
    cmd=['node','testes/roda.mjs','wasm/marlim3.mjs',str(c),str(s)] if exe is None else [str(base/exe/'Marlim3'),'-s',modo,'-i','modelo.mr3','-p',str(c)+'/','-d',str(s),'-o',str(s/'simulacao.log')]
    procs[nome]=subprocess.Popen(cmd,cwd=base if exe is None else c,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); saidas[nome]=s
for n,p in procs.items(): print(n,'codigo',p.wait())
import bisect
ruim=any(p.returncode for p in procs.values())
def interp(T,Y,t):
    i=min(max(bisect.bisect_left(T,t),1),len(T)-1); a,b=T[i-1],T[i]
    return Y[i] if b==a else Y[i-1]+(Y[i]-Y[i-1])*(t-a)/(b-a)
for f in sorted(saidas['nativo'].glob('TEND*.dat')):
    a=le(f)
    if 'v' not in a: continue
    for n in('perturbado','corrigido','wasm'):
        b=le(saidas[n]/f.name)
        T=[r[0] for r in a['v']]; Tb=[r[0] for r in b['v']]; out=[]
        for j in range(1,min(4,len(a['v'][0]))):
            Y=[r[j] for r in a['v']]; Z=[r[j] for r in b['v']]; esc=max(map(abs,Y)) or 1
            d=[abs(y-interp(Tb,Z,t))/esc for t,y in zip(T,Y)]; ini=next((t for t,x in zip(T,d) if x>1e-6),None)
            ruim|=n=='wasm' and sum(d)/len(d)>1e-2
            out.append(f"col{j}: max {max(d):.1e} media {sum(d)/len(d):.1e} desde t={ini}")
        print(f.name,n,len(T),len(Tb),' | '.join(out))
sys.exit(ruim)
