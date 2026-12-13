"""Sensibilidade exploratoria da coincidencia externa por amplitude.
Executada depois de observar os dados e o parecer. Nao e pre-registrada.
CLI: python codigo/revisoes_v314.py --output resultados-regenerados
"""
from pathlib import Path
import json, argparse, hashlib, importlib.util
import numpy as np
import pandas as pd

RECORTES=['todos','pico_ge_30','pico_lt_30','C1_ge_30','C1_lt_30',
          'C2_ge_30','C2_lt_30','ambos_ge_30','ambos_lt_30']
CATEGORIAS=['aneel','so_relampago','externos_uniao']
SEMENTE=42
REPLICAS=10000

def analisar_qp2(raiz, saida, cobertura_blocos):
    root=Path(raiz);out=Path(saida);out.mkdir(parents=True,exist_ok=True)
    e=pd.read_csv(out/'eventos_volume_v313.csv',parse_dates=['t']).rename(columns={'quedas':'drops'})
    o=pd.read_csv(root/'dados/energia_interrupcoes_2022H1.csv',parse_dates=['inicio'])
    o=o[o.tipo.str.startswith('N')].copy()
    o.loc[o.municipio=='B','inicio']+=pd.Timedelta(hours=1)
    energia=np.sort(o.loc[o.uc>=500,'inicio'].values.astype('datetime64[m]').astype('datetime64[ns]'))
    l=pd.read_csv(root/'dados/raios_glm_2022H1.csv',parse_dates=['hora'])
    glm=np.sort(l.loc[l.dist_km<=25,'hora'].values.astype('datetime64[ns]'))
    def ha(t):
        t=np.asarray(t,dtype='datetime64[ns]')
        return (np.searchsorted(energia,t+np.timedelta64(5,'m'),side='right')>
                np.searchsorted(energia,t-np.timedelta64(10,'m'),side='left')).astype(np.int8)
    def hg(t):
        t=np.asarray(t,dtype='datetime64[ns]')
        # Operador historico: ambos searchsorted left, janela [-30,+5).
        return (np.searchsorted(glm,t+np.timedelta64(5,'m'),side='left')>
                np.searchsorted(glm,t-np.timedelta64(30,'m'),side='left')).astype(np.int8)
    fn={'aneel':ha,'so_relampago':lambda t:hg(t)&(1-ha(t)),
        'externos_uniao':lambda t:ha(t)|hg(t)}
    limites=(np.datetime64('2022-01-01'),np.datetime64('2022-07-01'))
    deslocamentos=[k for k in range(-15,16) if k]
    subsets={'todos':e,'pico_ge_30':e[e.pico>=30],'pico_lt_30':e[e.pico<30]}
    for grupo in ['C1','C2','ambos']:
        subsets[grupo+'_ge_30']=e[(e.grupo==grupo)&(e.pico>=30)]
        subsets[grupo+'_lt_30']=e[(e.grupo==grupo)&(e.pico<30)]
    rows=[]
    for recorte in RECORTES:
        sub=subsets[recorte]
        for categoria in CATEGORIAS:
            # Reinicializacao documentada por celula; nao altera RNG da analise principal.
            r=cobertura_blocos(sub,fn[categoria],limites,deslocamentos,REPLICAS,np.random.default_rng(SEMENTE))
            rows.append(dict(recorte=recorte,categoria=categoria,eventos=len(sub),quedas=int(sub.drops.sum()),
                dias=int(sub.t.dt.normalize().nunique()),mediana_pico=float(sub.pico.median()),semente=SEMENTE,B=REPLICAS,**r))
    tab=pd.DataFrame(rows)
    # Listas de limites sao desdobradas para CSV numerico.
    for campo in [c for c in tab if c.endswith('ic95')]:
        tab[campo+'_inf']=tab[campo].map(lambda v:v[0])
        tab[campo+'_sup']=tab[campo].map(lambda v:v[1])
        tab=tab.drop(columns=campo)
    tab.to_csv(out/'qp2_amplitude_sensibilidade_v314.csv',index=False,lineterminator='\n')
    return dict(versao='3.14',exploratoria_pos_analise=True,detector_alterado=False,
        corte=30,recortes=RECORTES,categorias=CATEGORIAS,semente_por_celula=SEMENTE,B=REPLICAS,
        metodo='Monte Carlo por blocos diarios; IC percentil do bootstrap diario sobre observado menos media exata do nulo por dia.',
        ic='Nominal 95%, sem ajuste por selecao de recortes ou multiplicidade; nao e familia confirmatoria.',
        limites='Nao identifica causas, falso alarme real, equivalencia entre estratos ou estabilidade dos demais estimandos.',
        protocolo_sha256=hashlib.sha256((root/'PROTOCOLO_V314.md').read_bytes()).hexdigest(),linhas=rows)

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=root/'resultados');a=ap.parse_args()
    spec=importlib.util.spec_from_file_location('sbrc_nulos',root/'codigo/nulos_qp2.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    result=analisar_qp2(root,a.output,m.cobertura_blocos)
    p=a.output/'results.json';r=json.loads(p.read_text(encoding='utf8'))
    r['qp2_sensibilidade_amplitude_v314']=result
    p.write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8',newline='\n')
    print('Sensibilidade exploratoria v3.14:',len(result['linhas']),'celulas')
