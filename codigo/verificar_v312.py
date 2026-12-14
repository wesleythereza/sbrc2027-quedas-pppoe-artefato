"""Confere a revisao v3.12 a partir de CSVs/réplicas e fonte distribuida."""
from pathlib import Path
import json,math,re,hashlib
import numpy as np
import pandas as pd

import argparse
root=Path(__file__).resolve().parents[1]
_ap=argparse.ArgumentParser()
_ap.add_argument('--output',type=Path,default=root/'resultados')
_ap.add_argument('--reports',type=Path,default=root/'docs/verificacoes')
_a=_ap.parse_args();out=_a.output;_a.reports.mkdir(parents=True,exist_ok=True)
r=json.loads((out/'results.json').read_text(encoding='utf-8'))
checks=[]
def check(name,value):
 checks.append({'checagem':name,'ok':bool(value)})
 if not value:raise AssertionError(name)

check('versao e corpus',r['revisao_v312']['versao']=='3.12' and (r['sessoes'],r['assinantes'],r['quedas'],r['eventos'])==(283397,1922,140440,318))
check('protocolo corresponde ao executado',r['revisao_v312']['protocolo_sha256']==hashlib.sha256((root/'docs/historico/PROTOCOLO_V312.md').read_bytes()).hexdigest())
ab=pd.read_csv(out/'ablacao_coletivas_por_mes.csv')
a=pd.read_csv(out/'ablacao_inferencia_familiar_v312.csv')
boot=pd.read_csv(out/'ablacao_bootstrap_lift_v312.csv.gz')
check('oito contrastes e 50000 replicas',len(a)==8 and boot.shape==(50000,8) and not a.duplicated(['alvo','detector']).any())
for row in a.itertuples():
 f=ab[(ab.alvo==row.alvo)&(ab.detector==row.detector)]
 point=f[f.modo=='individual'].lift.mean()-f[f.modo=='todas'].lift.mean()
 check('efeito derivado das quatro coortes '+row.alvo+'/'+row.detector,math.isclose(point,row.delta_lift,abs_tol=1e-12))
 v=boot[row.alvo+'__'+row.detector]
 lo,hi=2*point-np.quantile(v,[1-.05/16,.05/16])
 check('IC Bonferroni basico independente '+row.alvo+'/'+row.detector,np.allclose([lo,hi],[row.ic_familiar95_basic_bonf_inf,row.ic_familiar95_basic_bonf_sup],atol=1e-12))
 check('IC ajustado contem IC marginal '+row.alvo+'/'+row.detector,row.ic_familiar95_basic_bonf_inf<=row.ic95_basic_inf<=row.ic95_basic_sup<=row.ic_familiar95_basic_bonf_sup)

# Alertas publicados reproduzem hits e composicao C2, independentemente das mascaras.
alerts=pd.read_csv(out/'ablacao_coletivas_alertas.csv')
counts=alerts.groupby(['t','modo','alvo','detector']).positivo.agg(['sum','size']).reset_index()
merged=ab.merge(counts,on=['t','modo','alvo','detector'],validate='one_to_one')
check('alertas reproduzem todos os 64 resultados',len(merged)==64 and (merged.hits==merged['sum']).all() and (merged.K==merged['size']).all())

sim=pd.read_csv(out/'detector_nulos_replicas_v312.csv.gz')
summary=pd.read_csv(out/'detector_nulos_resumo_v312.csv')
check('ambos os nulos publicados integralmente',len(sim)==20000 and sim.groupby('cenario').size().eq(10000).all())
for row in summary.itertuples():
 v=sim[sim.cenario==row.cenario][row.metrica]
 check('media e erro MC '+row.cenario+'/'+row.metrica,np.allclose([v.mean(),v.std(ddof=1)/math.sqrt(len(v))],[row.media,row.erro_MC_media],atol=1e-12))
check('unidades observadas distintas',r['qp1_nulos_sincronismo_v312']['observado']['blocos']==394 and r['qp1_nulos_sincronismo_v312']['observado']['eventos_fundidos']==318)
ratio=pd.read_csv(out/'qp3_lift_teto_por_mes_v312.csv')
f=ratio[(ratio.alvo=='dias10')&(ratio.detector=='persistencia')&(ratio.modo=='individual')]
check('lift relativo ao teto igual a precisao quando P>=K',(f.P>=f.K).all() and np.allclose(f.lift_sobre_teto,f.prec))

tex=(root/'manuscrito/main.tex').read_text(encoding='utf-8')
cites={k for group in re.findall(r'\\cite\w*\{([^}]+)\}',tex) for k in group.split(',')}
check('41 referencias preservadas',len(cites)==41)
check('autoria explicita preservada',all(name in tex for name in ['Wesley Barbosa Thereza','Carlos Eduardo Melo Mendes','Ubirajara Martin Coelho']))
check('sem virgulas decimais desprotegidas em matematica',not any(re.search(r'\d,\d',m) for m in re.findall(r'\$[^$]*\$',tex)))
check('janela de energia consistente','[-5, +10]' not in tex and '[-5,+10]' not in tex and '[-5,+10)' in tex)
check('idioma local e links configurados',r'\begin{otherlanguage}{english}' in tex and r'\babelprovide[hyphenrules=english]{english}' in tex and r'\input{links.tex}' in tex and ('/releases/tag/v'+(root/'VERSION').read_text().strip()) in tex)
check('conclusao calibrada','apenas IForest de cinco atributos' in tex and 'melhora a priorização da recorrência nos quatro' not in tex)
(_a.reports/'VERIFICACAO_V312.json').write_text(json.dumps({'versao':'3.12','checagens':checks,'total':len(checks)},ensure_ascii=False,indent=2),encoding='utf-8')
print('Verificacao v3.12: APROVADA;',len(checks),'checagens')
