"""Verificacao de integridade e consistencia das reanalises cientificas v3.11."""
from pathlib import Path
import json,math
import pandas as pd
import argparse
root=Path(__file__).resolve().parents[1]
_ap=argparse.ArgumentParser()
_ap.add_argument('--output',type=Path,default=root/'resultados')
_ap.add_argument('--reports',type=Path,default=root/'docs/verificacoes')
_a=_ap.parse_args();out=_a.output;_a.reports.mkdir(parents=True,exist_ok=True)
r=json.loads((out/'results.json').read_text(encoding='utf-8'))
checks=[]
def check(name,condition):
 checks.append({'checagem':name,'ok':bool(condition)})
 if not condition:raise AssertionError(name)
check('integridade corpus',(r['sessoes'],r['assinantes'],r['quedas'],r['eventos'])==(283397,1922,140440,318))
p=pd.read_csv(out/'contraste_A_pareado.csv')
check('pareamento derivado dos dados',len(p)==17 and p.C1.sum()==14 and p.C2.sum()==0)
check('McNemar bilateral',math.isclose(r['contraste_A_pareado_v311']['mcnemar_exato_bilateral'],2**(-13)))
a=pd.read_csv(out/'ablacao_coletivas_por_mes.csv')
check('comparacoes simetricas',len(a)==64 and set(a.t)=={2,3,4,5} and set(a.K)=={120})
for key,frame in a.groupby(['t','alvo','detector']):
 check('mesmo alvo e coorte '+str(key),frame.N.nunique()==1 and frame.P.nunique()==1 and set(frame.modo)=={'todas','individual'})
check('precisao e lift coerentes',((a.prec-a.hits/a.K).abs()<1e-10).all() and ((a.lift-a.prec/(a.P/a.N)).abs()<1e-10).all())
for detector in ['persistencia','contagem','logreg','iforest_5vars']:
 y=a[(a.detector==detector)&(a.modo=='individual')&(a.alvo=='dias10')]
 check('linha de base preservada '+detector,round(y.lift.mean(),2)==r['qp3_4pares_unificado'][detector]['lift'])
tt=pd.read_csv(out/'qp3_tetos_por_mes.csv')
check('tetos fisicamente possiveis',((tt.precisao_max<=1)&(tt.cobertura_max<=1)).all())
check('contagem e teste GLM',r['tost_exposicao_intensa_v311']['n_exposto']==24 and r['tost_exposicao_intensa_v311']['n_controle']==11)
check('sensibilidade nao uniforme',r['tost_exposicao_intensa_v311']['tost_p']['9']>.05 and r['tost_exposicao_intensa_v311']['tost_p']['15']<.05)
check('familia de oito preservada',len(r['qp2_familia_primaria_8'])==8)
(_a.reports/'VERIFICACAO.json').write_text(json.dumps({'versao':'3.11','checagens':checks},ensure_ascii=False,indent=2),encoding='utf-8')
print('Verificacao v3.11: APROVADA;',len(checks),'checagens')
