"""Sensibilidade descritiva pós-análise, sem alteração do detector ou inferência.
Uso independente: python codigo/revisoes_v313.py [raiz-do-artefato].
"""
from pathlib import Path
import sys,json
import pandas as pd

def analisar_volume(raiz, saida=None):
    root=Path(raiz);out=Path(saida) if saida is not None else root/'resultados'
    s=pd.read_csv(root/'dados/sessoes_pseudonimizadas_2022H1.csv.gz',parse_dates=['inicio','fim'])
    d=s[s.causa.isin(['Lost-Carrier','NAS-Error','NAS-Reboot']) & s.fim.notna()].copy()
    d=d[d.fim.dt.month<=6]
    d['bin']=d.fim.dt.floor('2min')
    d['mass']=d.groupby('bin').assinante.transform('nunique')>=10
    b=d[d.mass].groupby('bin').agg(pico=('assinante','nunique')).reset_index()
    b['eid']=(b.bin.diff().dt.total_seconds().fillna(1e9)>120).cumsum()-1
    e=b.groupby('eid').agg(t=('bin','min'),pico=('pico','max')).reset_index()
    pub=pd.read_csv(out/'eventos.csv',parse_dates=['t'])
    assert e[['t','pico']].rename(columns={'pico':'n'}).equals(pub[['t','n']])
    dm=d[d.mass].copy();dm['eid']=dm.bin.map(dict(zip(b.bin,b.eid)))
    counts=dm.groupby('eid').size()
    e['quedas']=e.eid.map(counts);e['grupo']=pub.grupo
    e.to_csv(out/'eventos_volume_v313.csv',index=False, lineterminator='\n')
    rows=[]
    for corte in [30,50,100]:
        menor=e.pico<corte
        picos=int(e.loc[menor,'pico'].sum());quedas=int(e.loc[menor,'quedas'].sum())
        rows.append(dict(corte_pico=corte,eventos_menores=int(menor.sum()),eventos_restantes=int((~menor).sum()),
            soma_picos_menores=picos,soma_picos_total=int(e.pico.sum()),pct_soma_picos_menores=100*picos/e.pico.sum(),
            quedas_menores=quedas,quedas_coletivas=int(len(dm)),quedas_restantes=int(len(dm)-quedas),quedas_total=int(len(d)),
            pct_volume_coletivo_menores=100*quedas/len(dm),pct_quedas_total_restantes=100*(len(dm)-quedas)/len(d)))
    f=pd.DataFrame(rows);f.to_csv(out/'qp1_amplitude_volume_v313.csv',index=False, lineterminator='\n')
    return dict(versao='3.13',exploratoria_pos_analise=True,detector_alterado=False,
        unidade_volume='Registros de quedas nos blocos coletivos de cada evento fundido; nao soma dos picos.',
        cenarios=f.to_dict('records'))

if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
    result=analisar_volume(root)
    p=root/'resultados/results.json';r=json.loads(p.read_text(encoding='utf8'))
    r['qp1_sensibilidade_amplitude_v313']=result
    p.write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
