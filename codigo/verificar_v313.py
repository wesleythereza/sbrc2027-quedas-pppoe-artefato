"""Confere resultados descritivos da v3.13 e condições preservadas da análise."""
from pathlib import Path
import json,hashlib,re
import numpy as np,pandas as pd
import argparse
root=Path(__file__).resolve().parents[1]
_ap=argparse.ArgumentParser()
_ap.add_argument('--output',type=Path,default=root/'resultados')
_ap.add_argument('--reports',type=Path,default=root/'docs/verificacoes')
_a=_ap.parse_args();out=_a.output;_a.reports.mkdir(parents=True,exist_ok=True)
checks=[]
def check(name,value):
 checks.append(dict(checagem=name,ok=bool(value)))
 if not value:raise AssertionError(name)
r=json.loads((out/'results.json').read_text(encoding='utf8'))
e=pd.read_csv(out/'eventos_volume_v313.csv',parse_dates=['t'])
old=pd.read_csv(out/'eventos.csv',parse_dates=['t'])
f=pd.read_csv(out/'qp1_amplitude_volume_v313.csv')
check('eventos originais preservados',e[['t','pico']].rename(columns={'pico':'n'}).equals(old[['t','n']]))
check('volume e corpus',(len(e),int(e.quedas.sum()),r['quedas'])==(318,73089,140440))
for z in f.itertuples():
 small=e.pico<z.corte_pico
 check(f'contagem corte {z.corte_pico}',small.sum()==z.eventos_menores and (~small).sum()==z.eventos_restantes)
 check(f'volume corte {z.corte_pico}',e.loc[small,'quedas'].sum()==z.quedas_menores and e.loc[~small,'quedas'].sum()==z.quedas_restantes)
 check(f'denominadores corte {z.corte_pico}',np.allclose([100*z.quedas_menores/z.quedas_coletivas,100*z.quedas_restantes/z.quedas_total],[z.pct_volume_coletivo_menores,z.pct_quedas_total_restantes]))
check('corte 30 tem 188 eventos e 2237 quedas menores',int(f.iloc[0].eventos_restantes)==188 and int(f.iloc[0].quedas_menores)==2237)
check('3,06 e 50,45 corretos',np.allclose([f.iloc[0].pct_volume_coletivo_menores,f.iloc[0].pct_quedas_total_restantes],[3.060652081708602,50.45001424095699]))
check('analise declarada exploratoria e detector preservado',r['qp1_sensibilidade_amplitude_v313']['exploratoria_pos_analise'] and not r['qp1_sensibilidade_amplitude_v313']['detector_alterado'])
code=(root/'codigo/pipeline.py').read_text(encoding='utf8');tex=(root/'manuscrito/main.tex').read_text(encoding='utf8')
check('gerador e texto com janela semiaberta',"label='Janela [−5, +10)'" in code and "label='Janela [−5, +10]'" not in code and '[-5,+10)' in tex)
check('funcao de volume integrada na pipeline',"R['qp1_sensibilidade_amplitude_v313'] = analisar_volume(ROOT, OUT)" in code)
check('PPPoE protegido nos dois resumos',tex.count(r'\mbox{PPPoE}')==2)
check('URL legivel e destino da versao atual',('/releases/tag/v'+(root/'VERSION').read_text().strip()) in tex and r'\url{https://github.com/' in tex)
check('alinhamento temporal explicito','em $t+1$' in tex and 'em $t$; a comparação' in tex)
check('inferencias condicionais preservadas','apenas IForest de cinco atributos' in tex and 'hipótese que esta ablação não isola' in tex and 'falsos alarmes reais' in tex)
check('autoria e 41 referencias',all(x in tex for x in ['Wesley Barbosa Thereza','Carlos Eduardo Melo Mendes','Ubirajara Martin Coelho']) and len({k for g in re.findall(r'\\cite\w*\{([^}]+)\}',tex) for k in g.split(',')})==41)
check('dados da figura disponiveis para comparacao cientifica',(out/'fig_energia_dados.json').is_file() and len(json.loads((out/'fig_energia_dados.json').read_text(encoding='utf8'))['eixos'])==2)
(_a.reports/'VERIFICACAO_V313.json').write_text(json.dumps(dict(versao='3.13',total=len(checks),checagens=checks),ensure_ascii=False,indent=2),encoding='utf8')
print('Verificação v3.13: APROVADA;',len(checks),'checagens')
