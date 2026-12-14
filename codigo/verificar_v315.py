"""Audita relato estatistico, conservacao da ciencia e regressões de apresentação."""
from pathlib import Path
import argparse,json,re,math
import numpy as np
import pandas as pd

root=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=root/'resultados');ap.add_argument('--reports',type=Path,default=root/'docs/verificacoes');a=ap.parse_args()
r=json.loads((a.output/'results.json').read_text(encoding='utf-8'));tex=(root/'manuscrito/main.tex').read_text(encoding='utf-8');checks=[]
def check(name,ok):
    checks.append({'checagem':name,'ok':bool(ok)})
    assert ok,name

fam=r['qp2_familia_primaria_8'];ps=np.array([x['p_mc'] for x in fam]);order=np.argsort(ps,kind='stable');adj=np.empty(8);adj[order]=np.minimum(1,np.maximum.accumulate(ps[order]*np.arange(8,0,-1)))
check('oito valores Holm recalculados',len(fam)==8 and np.allclose(adj,[x['p_holm8'] for x in fam],atol=1e-12))
check('seis rejeicoes e duas nao rejeicoes',sum(x['rejeita_5pct'] for x in fam)==6 and len([x for x in fam if not x['rejeita_5pct']])==2)
def dec(v,n):return f'{v:.{n}f}'.replace('.',',')
for x in fam:
    if x['teste'].startswith('energia_'):
        _,reg,_,g=x['teste'].split('_');z=next(v for v in r['energia'] if v['reg']==reg and v['grupo']==g and v['minuc']==500)
        label='ANEEL '+reg+'--'+g;obs=z['pct']
    else:
        key=x['teste'].removeprefix('raios_');z=r['raios'][key];g=key.removesuffix('_25km');label='GLM '+('total' if g=='todos' else g);obs=z['obs']
    def pfmt(v,piso):return '$\\leq$'+dec(piso,4) if math.isclose(v,piso,rel_tol=1e-9) else dec(v,3)
    expected=f"{label} & {z['hit']}/{z['n']} ({dec(obs,1)}) & {dec(z['nulo_mc'],2)} & {pfmt(x['p_mc'],1e-4)} & {pfmt(x['p_holm8'],8e-4)}"
    check('linha primaria derivada dos resultados '+x['teste'],expected in tex)
check('unidades distintas e nulo MC identificados','ANEEL usa interrupções' in tex and 'GLM usa eventos PPPoE' in tex and 'Nulo MC por blocos diários' in tex)
check('piso MC explicado','piso MC arredondado é 0,0001' in tex)
ab=pd.read_csv(a.output/'ablacao_inferencia_familiar_v312.csv')
def sg(v):return ('$-$' if v<0 else '')+dec(abs(v),2)
for _,row in ab.iterrows():
    check('tabela 7 IC ajustado derivado '+row.alvo+'/'+row.detector,f"{dec(row.lift_todas,2)}/{dec(row.lift_individual,2)} & {dec(row.delta_lift,2)} & {sg(row.ic_familiar95_basic_bonf_inf)} a {sg(row.ic_familiar95_basic_bonf_sup)}" in tex)
check('sensibilidades fora da familia resumidas no texto','cortes ANEEL de 200 e 1.000 UCs' in tex and '40,9\\%--44,4\\%' in tex and 'não em ``ambos\'\'' in tex)
check('disponibilidade sem publicacao pendente','Publicação pendente' not in tex and 'destino previsto' not in tex)
q=pd.read_csv(a.output/'qp2_amplitude_sensibilidade_v314.csv');u=q[q.categoria=='externos_uniao'].set_index('recorte')
for cut in ['pico_ge_30','pico_lt_30']:
    z=u.loc[cut]
    check('efeitos por evento acessiveis '+cut,dec(z.excesso_ev_pct,1) in tex)
check('incertezas amplitude e sem teste de diferenca','21,0--41,0' in tex and '$-0{,}9$ a 27,3' in tex and 'nem testam diferenças entre estratos' in tex)
check('130 pequenos e 318 principais preservados','Nos 130 menores' not in tex and 'nos 130 menores' in tex and 'A análise principal mantém os 318 eventos.' in tex)
check('f1 medianas completas e N','1,76 e 1,80~min, respectivamente' in tex and '$N=32$' in tex and '$N=23$' in tex)
check('f2 esperado ao acaso','O número de eventos esperado ao acaso depende do nulo adotado.' in tex and 'A contagem de eventos depende do nulo adotado.' not in tex)
check('f3 interpretacao fisica cautelosa','O padrão sugere exposição diferenciada' in tex and 'O padrão indica exposição diferenciada' not in tex)
check('contraste pareado preservado',math.isclose(r['contraste_A_pareado_v311']['mcnemar_exato_bilateral'],2**-13))
check('inferencias e alternativas mantidas',all(s in tex for s in ['residual estatístico','H1: elemento comum','H2: interrupção elétrica','falsos alarmes reais','condiciona nos rankings']))
check('restricoes de equivalencia mantidas',all(s in tex for s in ['-7{,}5','+4{,}8','-12{,}0','$\\pm9$','24 expostos e 11 controles','0{,}00003']))
check('sem promessas de ganho universal','apenas IForest de cinco atributos' in tex and 'sem ganho detectado da regressão' in tex)
check('LF nos dois insumos',all(b'\r\n' not in (root/'dados'/n).read_bytes() for n in ['energia_interrupcoes_2022H1.csv','raios_glm_2022H1.csv']))
check('politica LF versionada','/dados/*.csv text eol=lf' in (root/'.gitattributes').read_text())
check('link da versao atual',('/releases/tag/v'+(root/'VERSION').read_text().strip()) in tex)
readme=(root/'README.md').read_text(encoding='utf-8')
check('README autonomo sem conversa editorial','parecer' not in readme.lower() and 'avaliador' not in readme.lower())
check('README recursos seguranca e reproducao',all(s in readme for s in ['VALIDACAO_V315.json','teste mínimo','não requer administrador','--output','python -I','Linux/Python 3.13.18']) and 'ainda não publicadas' not in readme)
val=(root/'docs/VALIDACAO_V315.json').read_text(encoding='utf-8')
check('registros sem caminhos absolutos locais',':\\\\' not in val and 'C:/' not in val and '/home/' not in val and '/tmp/' not in val)
a.reports.mkdir(parents=True,exist_ok=True)
(a.reports/'VERIFICACAO_V315.json').write_text(json.dumps({'versao':'3.15','total':len(checks),'checagens':checks},ensure_ascii=False,indent=2),encoding='utf-8',newline='\n')
print('Verificação v3.15: APROVADA;',len(checks),'checagens')
