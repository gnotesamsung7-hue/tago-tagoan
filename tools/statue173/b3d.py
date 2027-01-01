# Minimal Blitz3D .b3d reader (written for this project; reads data only).
import struct
class R:
    def __init__(s,b,o=0): s.b=b; s.o=o
    def i(s,n=1): v=struct.unpack_from('<%di'%n,s.b,s.o); s.o+=4*n; return v if n>1 else v[0]
    def f(s,n=1): v=struct.unpack_from('<%df'%n,s.b,s.o); s.o+=4*n; return v if n>1 else v[0]
    def z(s): q=s.b.index(b'\0',s.o); t=s.b[s.o:q].decode('latin1'); s.o=q+1; return t
def chunks(b,o,end):
    while o+8<=end:
        tag=b[o:o+4].decode('latin1'); n=struct.unpack_from('<i',b,o+4)[0]; yield tag,o+8,o+8+n; o+=8+n
def parse(path):
    b=open(path,'rb').read(); out={'texs':[],'brus':[],'root':None}
    def node(o,end):
        r=R(b,o); nd={'name':r.z(),'pos':r.f(3),'scl':r.f(3),'rot':r.f(4),'kids':[],'mesh':None,'bone':None,'keys':[],'anim':None}
        for tag,s,e in chunks(b,r.o,end):
            if tag=='NODE': nd['kids'].append(node(s,e))
            elif tag=='MESH': nd['mesh']=mesh(s,e)
            elif tag=='BONE':
                rr=R(b,s); w=[]
                while rr.o<e: w.append((rr.i(),rr.f()))
                nd['bone']=w
            elif tag=='KEYS':
                rr=R(b,s); fl=rr.i(); ks=[]
                while rr.o<e:
                    k={'f':rr.i()}
                    if fl&1: k['p']=rr.f(3)
                    if fl&2: k['s']=rr.f(3)
                    if fl&4: k['r']=rr.f(4)
                    ks.append(k)
                nd['keys'].append(ks)
            elif tag=='ANIM':
                rr=R(b,s); nd['anim']=(rr.i(),rr.i(),rr.f())
        return nd
    def mesh(o,end):
        r=R(b,o); m={'brush':r.i(),'v':[],'n':[],'uv':[],'tris':[]}
        for tag,s,e in chunks(b,r.o,end):
            if tag=='VRTS':
                rr=R(b,s); fl,ts,tz=rr.i(3)
                while rr.o<e:
                    m['v'].append(rr.f(3))
                    if fl&1: m['n'].append(rr.f(3))
                    if fl&2: rr.f(4)
                    tc=[rr.f(tz) if tz>1 else (rr.f(),) for _ in range(ts)]
                    m['uv'].append(tc[0] if ts else (0,0))
            elif tag=='TRIS':
                rr=R(b,s); br=rr.i(); t=[]
                while rr.o<e: t.append(rr.i(3))
                m['tris'].append((br,t))
        return m
    for tag,s,e in chunks(b,0,len(b)):
        if tag!='BB3D': continue
        r=R(b,s); r.i()
        for t2,s2,e2 in chunks(b,r.o,e):
            if t2=='TEXS':
                rr=R(b,s2)
                while rr.o<e2: out['texs'].append(rr.z()); rr.f(7) if False else rr.i(2); rr.f(5)
            elif t2=='BRUS':
                rr=R(b,s2); nt=rr.i()
                while rr.o<e2:
                    nm=rr.z(); col=rr.f(4); rr.f(); rr.i(2); tx=[rr.i() for _ in range(nt)]
                    out['brus'].append({'name':nm,'col':col,'tex':tx})
            elif t2=='NODE': out['root']=node(s2,e2)
    return out
if __name__=='__main__':
    import sys; d=parse(sys.argv[1])
    def pr(n,dep=0):
        m=n['mesh']; print('  '*dep,n['name'],n['pos'],n['scl'],n['rot'],'mesh' if m else '', (len(m['v']),sum(len(t) for _,t in m['tris'])) if m else '', 'bone' if n['bone'] is not None else '', 'anim',n['anim'])
        for k in n['kids']: pr(k,dep+1)
    print(d['texs'],d['brus']); pr(d['root'])
    m=d['root']['mesh'] or d['root']['kids'][0]['mesh']
