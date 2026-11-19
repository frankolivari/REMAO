import sys,time,random,subprocess,os,tempfile,pathlib
sys.path.insert(0,'game/tests')
from cliente_ws import Cliente
import os
P=int(os.environ.get("PUERTO","18111"))
d=pathlib.Path(tempfile.mkdtemp())
srv=subprocess.Popen([sys.executable,'game/server/main.py','--puerto',str(P)],env=dict(os.environ,MAO_DATOS=str(d),MAO_PUERTO=str(P),MAO_DEBUG='1'),stdout=open(d/'log','w'),stderr=subprocess.STDOUT)
for _ in range(60):
    try: Cliente(puerto=P); break
    except OSError: time.sleep(0.5)
c=Cliente(puerto=P)
c.mandar({'t':'entrar','usuario':f'q{random.randint(1,99999)}','clave':'clave123','crear':True}); c.esperar('login'); c.esperar('personajes')
c.mandar({'t':'crear_pj','nombre':'Dbg'+''.join(random.choice('abcdef') for _ in range(5)),'genero':'b','pelo':1,'color_pelo':1,'piel':0,'clase':1})
m=c.esperar('personajes',cond=lambda m:m['lista']); c.mandar({'t':'jugar','id':m['lista'][0]['id']}); c.esperar('mapa',timeout=60)
def g(t,p=0.4):
    c.mandar({'t':'chat','texto':t}); c.drenar(p)
g('/nivel 300'); g('/regla monstruos_agresivos 0'); g('/etapas')
g('/ir '+sys.argv[1],3)
for v in range(int(sys.argv[2]) if len(sys.argv)>2 else 12):
    g('/vaciar',0.4); g('/tocar',0.4)
    c.todos('aviso'); g('/vivos',0.4); g('/etapa',0.4)
    print(v,[x['texto'][:600] for x in c.todos('aviso')], 'fin' if c.todos('etapa_fin') else '')
srv.terminate()
