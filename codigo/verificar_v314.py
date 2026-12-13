"""Confere os recortes exploratorios, denominadores e arquivos de reproducao."""
from pathlib import Path
import argparse,json,hashlib,gzip
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=root/'resultados')
ap.add_argument('--reports',type=Path,default=root/'docs/verificacoes');a=ap.parse_args()
out=a.output;checks=[]
def check(nome,valor):
    assert bool(valor),nome
    checks.append(dict(checagem=nome,ok=True))
r=json.loads((out/'results.json').read_text(encoding='utf8'))
s=r['qp2_sensibilidade_amplitude_v314']
q=pd.read_csv(out/'qp2_amplitude_sensibilidade_v314.csv')
e=pd.read_csv(out/'eventos_volume_v313.csv',parse_dates=['t'])
check('27 celulas e sem duplicatas',len(q)==27 and not q.duplicated(['recorte','categoria']).any())
check('protocolo da execucao',s['protocolo_sha256']==hashlib.sha256((root/'PROTOCOLO_V314.md').read_bytes()).hexdigest())
check('semente replicas e declaracao exploratoria',q.semente.eq(42).all() and q.B.eq(10000).all() and s['exploratoria_pos_analise'] and not s['detector_alterado'])
u=q[q.categoria=='externos_uniao'].set_index('recorte')
check('base observada preservada',(int(u.loc['todos'].eventos),int(u.loc['todos'].quedas),int(u.loc['todos'].obs_ev))==(318,73089,106))
for corte,mask in [('pico_ge_30',e.pico>=30),('pico_lt_30',e.pico<30)]:
    z=u.loc[corte]
    check('denominadores '+corte,int(z.eventos)==int(mask.sum()) and int(z.quedas)==int(e.loc[mask,'quedas'].sum()))
for grupo in ['C1','C2','ambos']:
    for sufixo,mask in [('ge_30',e.pico>=30),('lt_30',e.pico<30)]:
        mask=mask&(e.grupo==grupo);z=u.loc[grupo+'_'+sufixo]
        check('recorte '+grupo+'_'+sufixo,int(z.eventos)==int(mask.sum()) and int(z.quedas)==int(e.loc[mask,'quedas'].sum()) and np.isclose(z.mediana_pico,e.loc[mask,'pico'].median()))
check('eventos e coincidencias por estrato somam total',int(u.loc['pico_ge_30'].obs_ev+u.loc['pico_lt_30'].obs_ev)==int(u.loc['todos'].obs_ev) and int(u.loc['pico_ge_30'].eventos+u.loc['pico_lt_30'].eventos)==318)
for recorte,sub in q.groupby('recorte'):
    z=sub.set_index('categoria')
    check('categorias externas disjuntas '+recorte,z.loc['aneel'].obs_ev+z.loc['so_relampago'].obs_ev==z.loc['externos_uniao'].obs_ev and z.loc['aneel'].obs_dr+z.loc['so_relampago'].obs_dr==z.loc['externos_uniao'].obs_dr)
    check('estimativa e denominador '+recorte,np.allclose(sub.obs_ev_pct,100*sub.obs_ev/sub.eventos,atol=.051) and np.allclose(sub.obs_dr_pct,100*sub.obs_dr/sub.quedas,atol=.051))
check('resultado desfavoravel acessivel',int(u.loc['C2_lt_30'].eventos)==17 and int(u.loc['C2_lt_30'].obs_ev)==0 and u.loc['C2_lt_30'].excesso_ev_pct<0)
for campo in ['excesso_ev_boot_ic95','excesso_dr_boot_ic95']:
    check('limites ordenados '+campo,(q[campo+'_inf']<=q[campo+'_sup']).all())
ab=pd.read_csv(out/'ablacao_inferencia_familiar_v312.csv')
v=ab[(ab.alvo=='dias10')&(ab.detector=='iforest_5vars')].iloc[0]
check('diferenca calculada antes de arredondar',np.isclose(v.delta_lift,v.lift_individual-v.lift_todas) and round(v.delta_lift,2)==1.18)
check('cinco figuras com dados',len(list(out.glob('fig_*_dados.json')))==5)
for f in sorted(out.glob('*.csv*')):
    data=gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes()
    check('LF explicito '+f.name,b'\r\n' not in data)
a.reports.mkdir(parents=True,exist_ok=True)
(a.reports/'VERIFICACAO_V314.json').write_text(json.dumps(dict(versao='3.14',total=len(checks),checagens=checks),ensure_ascii=False,indent=2),encoding='utf8',newline='\n')
print('Verificacao v3.14: APROVADA;',len(checks),'checagens')
