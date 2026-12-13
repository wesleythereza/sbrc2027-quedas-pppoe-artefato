"""Serializacao explicita de figuras e seus dados, sem exigir bytes PDF iguais."""
from pathlib import Path
import json
import numpy as np

def _lista(a):
    arr=np.asarray(a)
    if arr.dtype.kind in 'biuf':
        return [float(v) if np.isfinite(v) else None for v in arr.ravel()]
    return [str(v) for v in arr.ravel()]

def salvar_figura(fig, caminho):
    caminho=Path(caminho)
    dados=[]
    for ax in fig.axes:
        linhas=[dict(x=_lista(l.get_xdata()),y=_lista(l.get_ydata()),rotulo=l.get_label()) for l in ax.lines]
        textos=[dict(texto=t.get_text(),posicao=_lista(t.get_position())) for t in ax.texts]
        formas=[]
        for p in ax.patches:
            if all(hasattr(p,k) for k in ['get_x','get_y','get_width','get_height']):
                formas.append(dict(tipo=type(p).__name__,caixa=[float(p.get_x()),float(p.get_y()),float(p.get_width()),float(p.get_height())]))
            else:
                formas.append(dict(tipo=type(p).__name__,vertices=_lista(p.get_path().vertices)))
        dados.append(dict(titulo=ax.get_title(),x=ax.get_xlabel(),y=ax.get_ylabel(),
                          limites_x=_lista(ax.get_xlim()),limites_y=_lista(ax.get_ylim()),
                          linhas=linhas,textos=textos,formas=formas))
    caminho.with_name(caminho.stem+'_dados.json').write_text(
        json.dumps(dict(esquema=1,eixos=dados),ensure_ascii=False,indent=2),encoding='utf8',newline='\n')
    fig.savefig(caminho,metadata={'CreationDate':None,'ModDate':None})
