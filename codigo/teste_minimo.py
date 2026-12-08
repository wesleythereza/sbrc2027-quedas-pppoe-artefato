"""Teste mínimo do artefato (menos de 15 s): confere dependências, integridade dos dados e o primeiro resultado
do artigo (52% das quedas de instabilidade em eventos em massa; 318 eventos).
Uso: python3 codigo/teste_minimo.py   (a partir da raiz do artefato)
"""
import os, sys
import numpy as np, pandas as pd
import scipy, sklearn, matplotlib  # noqa: F401  (só confere que as dependências estão instaladas)

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados')
S = pd.read_csv(os.path.join(D, 'sessoes_pseudonimizadas_2022H1.csv.gz'), parse_dates=['inicio', 'fim'])
ok = True
def confere(nome, obtido, esperado):
    global ok
    bate = obtido == esperado; ok &= bate
    print(f"{'OK ' if bate else 'ERRO'} {nome}: {obtido} (esperado {esperado})")
confere('sessões', len(S), 283397)
confere('assinantes', S.assinante.nunique(), 1922)
for f, n in [('energia_interrupcoes_2022H1.csv', None), ('raios_glm_2022H1.csv', 44116)]:
    x = pd.read_csv(os.path.join(D, f))
    if n: confere(f, len(x), n)
    else: print(f'OK  {f}: {len(x)} linhas')
# eventos em massa: >= 10 assinantes distintos com queda de instabilidade no mesmo intervalo de 2 min
d = S[S.causa.isin(['Lost-Carrier', 'NAS-Error', 'NAS-Reboot'])].dropna(subset=['fim']).copy()
d = d[d.fim.dt.month <= 6]   # o relatório de junho inclui o dia 1º de julho
d['bin'] = d.fim.dt.floor('2min')
d['mass'] = d.groupby('bin').assinante.transform('nunique') >= 10
confere('% de quedas em eventos em massa', round(100 * d.mass.mean()), 52)
b = np.sort(d[d.mass].bin.unique())
confere('eventos em massa', int(1 + (np.diff(b) > np.timedelta64(2, 'm')).sum()), 318)
print('Teste mínimo:', 'APROVADO' if ok else 'FALHOU'); sys.exit(0 if ok else 1)
