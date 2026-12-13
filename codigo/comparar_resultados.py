"""Compara ciencia regenerada; NAO substitui SHA-256 do pacote.
CSV/CSV.GZ: mesmas colunas/linhas, strings exatas, numericos rtol=1e-10/atol=1e-12.
JSON: recursivo com as mesmas tolerancias; somente metadados ambientais declarados sao separados.
TeX: igualdade textual apos normalizar CRLF/LF. PDF: nao exige identidade binaria;
os cinco fig_*_dados.json devem existir e ser comparados. Inspecao visual permanece necessaria.
"""
from pathlib import Path
import argparse,json,math
import numpy as np
import pandas as pd

AMBIENTE={'ambiente_v311','ambiente_v312'}
def comparar_json(a,b,path='',meta=None):
    if path in AMBIENTE:
        if meta is not None:meta.append(dict(campo=path,referencia=a,regenerado=b))
        return
    if isinstance(a,dict):
        assert isinstance(b,dict) and a.keys()==b.keys(), 'Chaves JSON: '+path
        for k in a:comparar_json(a[k],b[k],path+'.'+k if path else k,meta)
    elif isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b),'Lista JSON: '+path
        for i,(x,y) in enumerate(zip(a,b)):comparar_json(x,y,path+'.'+str(i),meta)
    elif isinstance(a,(int,float)) and not isinstance(a,bool):
        assert isinstance(b,(int,float)) and (math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12) or (math.isnan(a) and math.isnan(b))), 'Numero JSON: '+path
    else:assert a==b,'Valor JSON: '+path

def comparar_pastas(ref,novo):
    ref=Path(ref);novo=Path(novo);checks=[];meta=[]
    names=sorted(p.name for p in ref.iterdir() if p.is_file())
    assert names==sorted(p.name for p in novo.iterdir() if p.is_file()),'Conjunto de saidas diferente'
    figs={p.name for p in ref.glob('fig_*_dados.json')}
    assert len(figs)==5,'Faltam dados verificaveis das cinco figuras'
    for name in names:
        a,b=ref/name,novo/name
        if name.endswith(('.csv','.csv.gz')):
            x,y=pd.read_csv(a),pd.read_csv(b)
            pd.testing.assert_frame_equal(x,y,check_dtype=False,check_exact=False,rtol=1e-10,atol=1e-12)
            tipo='tabela numerica/rotulos'
        elif name.endswith('.json'):
            comparar_json(json.loads(a.read_text(encoding='utf8')),json.loads(b.read_text(encoding='utf8')),meta=meta)
            tipo='JSON numerico/rotulos'
        elif name.endswith('.pdf'):
            assert a.with_name(a.stem+'_dados.json').name in figs,'PDF sem dados: '+name
            checks.append(dict(arquivo=name,ok=True,criterio='PDF presente; ciencia comparada no JSON de dados; bytes nao exigidos'))
            continue
        else:
            assert a.read_text(encoding='utf8')==b.read_text(encoding='utf8'),'Texto: '+name
            tipo='texto normalizado somente CRLF/LF'
        checks.append(dict(arquivo=name,ok=True,criterio=tipo))
    return dict(aprovado=True,rtol=1e-10,atol=1e-12,checagens=checks,metadados_ambientais=meta,
        limites='Comparacao cientifica dos arquivos e dados das curvas; nao valida causas ou o layout visual, nem substitui manifesto estrito.')

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1];p=argparse.ArgumentParser()
    p.add_argument('--reference',type=Path,default=root/'resultados')
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--report',type=Path);a=p.parse_args()
    r=comparar_pastas(a.reference,a.candidate)
    if a.report:
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8',newline='\n')
    print('Comparacao cientifica: APROVADA;',len(r['checagens']),'saidas')
