"""Pipeline reprodutível do artigo (SBRC 2027).
Entrada: dados/ (versão pública pseudonimizada com sanitização Nível 1; ver README).
Saída: resultados/ (results.json, tabelas .tex, figuras .pdf).
Uso: python3 codigo/pipeline.py   (a partir da raiz do artefato)
"""
import os, sys, json
import numpy as np, pandas as pd
from collections import Counter
from scipy.stats import spearmanr, fisher_exact, binomtest
from sklearn.ensemble import IsolationForest
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import FancyBboxPatch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
D = os.path.join(ROOT, 'dados'); OUT = os.path.join(ROOT, 'resultados')
os.makedirs(OUT, exist_ok=True)
R = {}  # todos os números citados no texto
INST = ['Lost-Carrier', 'NAS-Error', 'NAS-Reboot']   # quedas de instabilidade (RFC 2866)
BIN_MIN, THR = 2, 10                                   # evento em massa: >=10 assinantes no mesmo bin de 2 min
KS = [25, 50, 100, 120]; K_MAIN = 120                  # orçamento informado pelo provedor: ~120 clientes/mês
LIM = (np.datetime64('2022-01-01'), np.datetime64('2022-07-01'))
def dentro(t): return (t >= LIM[0]) & (t < LIM[1])

# Paleta Okabe-Ito acessível a daltônicos e legível em tons de cinza (com estilos de linha distintos)
C_BLUE, C_ORANGE, C_TEAL, C_PURPLE, C_GRAY = '#0072B2', '#D55E00', '#009E73', '#7c5cbf', '#555555'
plt.rcParams.update({'font.size': 9, 'font.family': 'serif', 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e5e5e5', 'grid.linewidth': .6, 'lines.linewidth': 1.6})

# ---------------------------------------------------------------- dados
S = pd.read_csv(os.path.join(D, 'sessoes_pseudonimizadas_2022H1.csv.gz'), parse_dates=['inicio', 'fim'])
S['m'] = S.inicio.dt.month
S['hm_fim'] = S.fim.dt.strftime('%H:%M')
R['sessoes'] = len(S); R['assinantes'] = int(S.assinante.nunique())
R['ativos_mes'] = S.groupby('m').assinante.nunique().astype(int).to_dict()
R['assin_grupo'] = S.groupby('grupo').assinante.nunique().astype(int).to_dict()
R['causas'] = S.causa.fillna('(sem fim)').value_counts().astype(int).to_dict()
nr = S[S.causa == 'NAS-Request']
R['nasreq_0030_pct'] = round(100 * nr.hm_fim.isin(['00:30', '00:31']).mean(), 1)
ur = S[S.causa == 'User-Request']
R['ureq_0500_n'] = int(ur.hm_fim.between('04:58', '05:05').sum())

d = S[S.causa.isin(INST) & S.fim.notna()].copy()
d['m'] = d.fim.dt.month; d = d[d.m <= 6]
d['bin'] = d.fim.dt.floor(f'{BIN_MIN}min'); d['day'] = d.fim.dt.date
R['quedas'] = len(d)
R['quedas_0500'] = int(d.hm_fim.between('04:58', '05:05').sum())

def mass_mask(df, bm, thr):
    b = df.fim.dt.floor(f'{bm}min')
    return df.groupby(b).assinante.transform('nunique') >= thr
R['sens'] = {f'{bm}min_{thr}': round(100 * mass_mask(d, bm, thr).mean(), 1) for bm in [1, 2, 5] for thr in [5, 10, 20]}
d['mass'] = mass_mask(d, BIN_MIN, THR)
R['pct_massa'] = round(100 * d.mass.mean(), 1)

# eventos: bins consecutivos fundidos
ev = d[d.mass].groupby('bin').agg(n=('assinante', 'nunique'), c2=('grupo', lambda s: (s == 'C2').mean())).reset_index()
ev['eid'] = (ev.bin.diff().dt.total_seconds().fillna(1e9) > 60 * BIN_MIN).cumsum()
bin_to_eid = dict(zip(ev['bin'], ev['eid'] - 1))
E = ev.groupby('eid').agg(t=('bin', 'min'), n=('n', 'max'), c2=('c2', 'mean')).reset_index(drop=True)
E['m'] = E.t.dt.month
E['grupo'] = np.where(E.c2 > .8, 'C2', np.where(E.c2 < .2, 'C1', 'ambos'))
R['eventos'] = len(E); R['eventos_grupo'] = E.grupo.value_counts().astype(int).to_dict()
R['ev_tam_mediana'] = E.groupby('grupo').n.median().to_dict()
R['ev_tarde_pct'] = round(100 * E.t.dt.hour.between(13, 18).mean(), 1)
c1t, c2t = E[E.grupo == 'C1'].t, E[E.grupo == 'C2'].t
R['ev_c1_coinc_c2'] = int(sum(((c2t - t).abs() <= pd.Timedelta(minutes=10)).any() for t in c1t))
E.to_csv(os.path.join(OUT, 'eventos.csv'), index=False)

# ---------------------------------------------------------------- QP1 por mês
def gini(x):
    x = np.sort(np.asarray(x, float)); n = len(x)
    return 0 if x.sum() == 0 else (2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum())
# Ordenação determinística de assinantes ativos para estabilidade entre versões do pandas
act = {m: np.sort(S[S.m == m].assinante.unique()) for m in range(1, 7)}
ind_cnt = {}
rows = []
for m in range(1, 7):
    x = d[d.m == m]; ind = x[~x.mass]
    c = ind.groupby('assinante').size().reindex(act[m], fill_value=0).sort_values(ascending=False, kind='stable'); ind_cnt[m] = c
    k = int(np.ceil(.05 * len(c)))
    rows.append(dict(mes=m, assinantes=len(act[m]), quedas=len(x), pct_massa=100 * x.mass.mean(), eventos=int((E.m == m).sum()),
                     quedas_ind=len(ind), top5=100 * c.iloc[:k].sum() / c.sum(), gini=gini(c.values), zero=100 * (c == 0).mean(),
                     massa_c2=100 * (x[x.mass].grupo == 'C2').mean()))
Q1 = pd.DataFrame(rows); Q1.to_csv(os.path.join(OUT, 'qp1_mes.csv'), index=False)
R['qp1_mes'] = Q1.round(2).to_dict('records')
pers = []
for m in range(1, 6):
    both = np.intersect1d(act[m], act[m + 1]); a = ind_cnt[m][both]; b = ind_cnt[m + 1][both]
    k = int(np.ceil(.05 * len(both)))
    ta = set(a.sort_values(ascending=False, kind='stable').index[:k]); tb = set(b.sort_values(ascending=False, kind='stable').index[:k])
    pers.append(dict(par=f'{m}-{m+1}', k=k, overlap=100 * len(ta & tb) / k, rho=spearmanr(a, b).statistic))
R['persist'] = pd.DataFrame(pers).round(3).to_dict('records')
tops = {m: set(ind_cnt[m].index[:int(np.ceil(.05 * len(ind_cnt[m])))]) for m in range(1, 7)}
cc = Counter(s for m in tops for s in tops[m]); R['top5_6meses'] = int(sum(v == 6 for v in cc.values()))

# calibração vs. simulador do ERI
amed = np.mean([len(act[m]) for m in act])
R['quedas_assin_dia'] = round(len(d) / amed / 181, 2)
g = S.religamento_s[S.causa.isin(INST)].dropna().astype(float); g = g[g >= 0]
R['relig_mediana_s'] = float(g.median()); R['relig_3min_pct'] = round(100 * (g <= 180).mean(), 1)
h = d.fim.dt.hour.value_counts(); R['pico_vale'] = round(h.max() / h.min(), 1)

# ---------------------------------------------------------------- QP3 detectores e ablação
rng = np.random.default_rng(7)
def feats(m):
    F = pd.DataFrame(index=act[m]); x = d[(d.m == m) & ~d.mass]
    F['drops'] = x.groupby('assinante').size(); F['lc'] = x[x.causa == 'Lost-Carrier'].groupby('assinante').size()
    dd = x.groupby(['assinante', 'day']).size(); F['days'] = dd.groupby('assinante').size(); F['maxday'] = dd.groupby('assinante').max()
    s = S[S.m == m]
    F['short'] = s[(s.duracao_min < 5) & s.causa.isin(INST)].groupby('assinante').size()
    F['short_ind'] = x[x.duracao_min < 5].groupby('assinante').size()
    rot = s.hm_fim.between('04:58', '05:05') | s.hm_fim.eq('23:59')
    F['ureq'] = s[(s.causa == 'User-Request') & ~rot].groupby('assinante').size()
    return F.fillna(0)
FE = {m: feats(m) for m in range(1, 7)}

def detect(F, K, name):
    if name == 'aleatorio': return list(rng.choice(F.index, K, replace=False))
    if name == 'contagem': return list(F.drops.sort_values(ascending=False, kind='stable').index[:K])
    if name == 'persistencia':
        return list(F.sort_values(['days', 'drops'], ascending=False, kind='stable').index[:K])
    if name == 'regras':
        sc = 2 * (F.maxday >= 6) + (F.days >= 10) + (F.short >= 10) + F.drops / 1e6
        sc = sc[sc >= 1]; return list(sc.sort_values(ascending=False, kind='stable').index[:K])
    if name == 'iforest':
        Xm = np.log1p(F[['drops', 'lc', 'days', 'maxday', 'short', 'ureq']].values)
        sc = pd.Series(-IsolationForest(n_estimators=300, random_state=0).fit(Xm).score_samples(Xm), index=F.index)
        return list(sc.sort_values(ascending=False, kind='stable').index[:K])
    if name == 'iforest_5vars':
        Xm = np.log1p(F[['drops', 'lc', 'days', 'maxday', 'short_ind']].values)
        sc = pd.Series(-IsolationForest(n_estimators=300, random_state=0).fit(Xm).score_samples(Xm), index=F.index)
        return list(sc.sort_values(ascending=False, kind='stable').index[:K])

DETS = ['persistencia', 'contagem', 'regras', 'iforest', 'aleatorio']
ALL_DETS = DETS + ['iforest_5vars']
res = []
for m in range(1, 6):
    F = FE[m]; Fn = FE[m + 1]; N = len(Fn)
    targets = {'dias10': set(Fn[Fn.days >= 10].index),
               'top5': set(Fn.drops.sort_values(ascending=False, kind='stable').index[:int(np.ceil(.05 * N))])}
    top5t = set(F.drops.sort_values(ascending=False, kind='stable').index[:int(np.ceil(.05 * len(F)))])
    targets['novos'] = targets['top5'] - top5t
    ranked_cache = {det: detect(F, len(F), det) for det in ALL_DETS if det != 'aleatorio'}
    for K in KS:
        for det in ALL_DETS:
            A = detect(F, K, 'aleatorio') if det == 'aleatorio' else ranked_cache[det][:K]
            for tn, T in targets.items():
                if tn == 'novos':
                    A2 = [a for a in ranked_cache[det] if a not in top5t][:K] if det != 'aleatorio' else list(rng.choice(sorted(set(F.index) - top5t), K, replace=False))
                    prev = len(T) / (len(F) - len(top5t)); hits = sum(a in T for a in A2)
                else:
                    prev = len(T) / N; hits = sum(a in T for a in A)
                res.append(dict(t=m, K=K, det=det, alvo=tn, prec=hits / K, prev=prev, lift=hits / K / prev, recall=hits / max(1, len(T))))

Q3_all = pd.DataFrame(res).groupby(['alvo', 'K', 'det'])[['prec', 'prev', 'lift', 'recall']].mean().reset_index()
Q3 = Q3_all[Q3_all.det.isin(DETS)].copy()
Q3.to_csv(os.path.join(OUT, 'qp3_detectores.csv'), index=False)
R['qp3'] = Q3.round(3).to_dict('records')

# ---------------------------------------------------------------- QP3 robustez e ablação
def proportion_confint(k, n, z=1.959964):
    ph = k / n; den = 1 + z * z / n; c = (ph + z * z / (2 * n)) / den
    h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return c - h, c + h

P3 = pd.DataFrame(res); pk = P3[(P3.K == K_MAIN) & (P3.alvo == 'dias10')]
rob = {}
for det in ALL_DETS:
    z = pk[pk.det == det]; hits = int(round((z.prec * K_MAIN).sum())); n = K_MAIN * len(z)
    lo, hi = proportion_confint(hits, n); pv = z.prev.mean()
    rob[det] = dict(lift_min=z.lift.min(), lift_max=z.lift.max(), prec=hits / n, prec_ic=[lo, hi], lift_ic=[lo / pv, hi / pv])
w = pk.pivot(index='t', columns='det', values='lift')
rob['contagem_vence_todos_pares'] = {o: int((w.contagem > w[o]).sum()) for o in ['persistencia', 'regras', 'iforest', 'iforest_5vars', 'aleatorio']}
rob['persistencia_vence_contagem_pares'] = int((w.persistencia > w.contagem).sum())
rob['sinal_p_unilateral'] = 0.5 ** len(w)
seeds = []
for sd in range(10):
    ls = []
    for m in range(1, 6):
        F = FE[m]; Fn = FE[m + 1]; T = set(Fn[Fn.days >= 10].index)
        Xm = np.log1p(F[['drops', 'lc', 'days', 'maxday', 'short', 'ureq']].values)
        sc = pd.Series(-IsolationForest(n_estimators=300, random_state=sd).fit(Xm).score_samples(Xm), index=F.index)
        A = sc.sort_values(ascending=False, kind='stable').index[:K_MAIN]; ls.append(sum(a in T for a in A) / K_MAIN / (len(T) / len(Fn)))
    seeds.append(np.mean(ls))
rob['iforest_sementes'] = dict(media=float(np.mean(seeds)), min=float(np.min(seeds)), max=float(np.max(seeds)))

dg = []
for m in range(1, 6):
    F = FE[m]; Ac = set(detect(F, K_MAIN, 'contagem')); Ai = set(detect(F, K_MAIN, 'iforest'))
    so_if = F.loc[sorted(Ai - Ac)]; so_c = F.loc[sorted(Ac - Ai)]
    dg.append(dict(n_so_if=len(so_if), if_drops=so_if.drops.median(), if_days=so_if.days.median(), if_ureq=so_if.ureq.median(), if_short=so_if.short.median(),
                   c_drops=so_c.drops.median(), c_days=so_c.days.median(), c_ureq=so_c.ureq.median(), if_zero_days_pct=100 * (so_if.days <= 2).mean(),
                   base_ureq=F.ureq.median()))
rob['if_vs_contagem'] = pd.DataFrame(dg).mean().round(1).to_dict()

# Perfil de religamento dos assinantes-mês cronicamente instáveis (days >= 10)
d_ind = d[~d.mass & d.religamento_s.notna() & (d.religamento_s >= 0)].copy()
med_rel_sub = d_ind.groupby(['m', 'assinante']).religamento_s.median()
chronic_pairs = [(m, s) for m in range(1, 7) for s in FE[m][FE[m].days >= 10].index if (m, s) in med_rel_sub.index]
cr_vals = np.array([med_rel_sub.loc[p] for p in chronic_pairs])
ab_if5 = Q3_all[(Q3_all.K == K_MAIN) & (Q3_all.det == 'iforest_5vars')].set_index('alvo')
R['qp3_ablacao'] = {
    'iforest_5vars_K120_dias10': dict(prec=round(float(ab_if5.loc['dias10', 'prec']), 3), lift=round(float(ab_if5.loc['dias10', 'lift']), 2)),
    'iforest_5vars_K120_novos': dict(prec=round(float(ab_if5.loc['novos', 'prec']), 3), lift=round(float(ab_if5.loc['novos', 'lift']), 2)),
    'cronicos_assin_mes': len(cr_vals),
    'cronicos_relig_med_ate_5min_pct': round(100 * float((cr_vals <= 300).mean()), 1),
    'cronicos_relig_med_4h_ou_mais_pct': round(100 * float((cr_vals >= 14400).mean()), 1),
}
R['qp3_robustez'] = rob

# ---------------------------------------------------------------- QP2 energia (ANEEL) + Monte Carlo (B=10.000)
O = pd.read_csv(os.path.join(D, 'energia_interrupcoes_2022H1.csv'), parse_dates=['inicio']).rename(columns={'inicio': 'ini'})
O['reg'] = O.municipio
O = O[O.tipo.str.startswith('N')]   # não programadas
FUSO_B_H = 1
O0 = O.copy()
O.loc[O.reg == 'B', 'ini'] = O.loc[O.reg == 'B', 'ini'] + pd.Timedelta(hours=FUSO_B_H)
R['aneel_ordens'] = O.groupby('reg').size().astype(int).to_dict()
ts = {g: np.sort(d[d.grupo == g].fim.values) for g in ['C1', 'C2']}

def cnt(t, t0, a=-5, b=10):
    t0 = np.asarray(t0, dtype='datetime64[m]').astype('datetime64[ns]')
    return np.searchsorted(t, t0 + np.timedelta64(b, 'm'), side='left') - np.searchsorted(t, t0 + np.timedelta64(a, 'm'))

SH = [k for k in range(-15, 16) if k]
B_MC = 10000
rng_mc = np.random.default_rng(42)

def mc_perm_test(hit_matrix, obs_hits):
    # hit_matrix: list of 1D arrays (valid shifted binary outcomes per event)
    n_ev = len(hit_matrix)
    lengths = np.array([len(v) for v in hit_matrix])
    max_len = lengths.max()
    padded = np.zeros((n_ev, max_len), dtype=np.int8)
    for i, v in enumerate(hit_matrix): padded[i, :len(v)] = v
    idx = (rng_mc.random((B_MC, n_ev)) * lengths).astype(int)
    sim_hits = padded[np.arange(n_ev), idx].sum(axis=1)
    return float(100 * sim_hits.mean() / n_ev), float((1 + (sim_hits >= obs_hits).sum()) / (1 + B_MC))

en = []
for reg in ['A', 'B']:
    for minuc in [200, 500, 1000]:
        o = O[(O.reg == reg) & (O.uc >= minuc)]; t0 = o.ini.values
        for g in ['C1', 'C2']:
            c = cnt(ts[g], t0); obs_h = int((c >= THR).sum())
            nul = []
            for k in SH:
                tsh = t0 + np.timedelta64(k, 'D'); tsh = tsh[dentro(tsh)]
                nul.append((cnt(ts[g], tsh) >= THR).mean())
            hm = []
            for ti in t0:
                cand = np.array([ti + np.timedelta64(k, 'D') for k in SH])
                cand = cand[dentro(cand)]
                hm.append((cnt(ts[g], cand) >= THR).astype(np.int8))
            mc_mean, mc_p = mc_perm_test(hm, obs_h)
            en.append(dict(reg=reg, minuc=minuc, grupo=g, n=len(c), hit=obs_h, pct=100 * (c >= THR).mean(),
                           nulo=100 * np.mean(nul), nulo_max=100 * np.max(nul),
                           p_emp=(1 + sum(v >= (c >= THR).mean() for v in nul)) / (1 + len(nul)),
                           nulo_mc=round(mc_mean, 2), p_mc=round(mc_p, 5)))
EN = pd.DataFrame(en); EN.to_csv(os.path.join(OUT, 'energia.csv'), index=False)
R['energia'] = EN.round({'pct': 1, 'nulo': 1, 'nulo_max': 1, 'p_emp': 3}).to_dict('records')

# varredura de defasagem (-2 a +2 h), >= 500 UC
var = []
for reg in ['A', 'B']:
    o = O0[(O0.reg == reg) & (O0.uc >= 500)]
    for lag in [-2, -1, 0, 1, 2]:
        t0 = o.ini.values + np.timedelta64(lag, 'h')
        var.append(dict(reg=reg, defasagem_h=lag, **{g: int((cnt(ts[g], t0) >= THR).sum()) for g in ['C1', 'C2']}, n=len(o)))
R['fuso_varredura'] = var

cA = cnt(ts['C1'], O[(O.reg == 'A') & (O.uc >= 500)].ini.values, -15, 10)
R['janela_A_-15_10'] = dict(hit=int((cA >= THR).sum()), n=len(cA))
oA = O[(O.reg == 'A') & (O.uc >= 500)]
r500 = EN[(EN.reg == 'A') & (EN.minuc == 500) & (EN.grupo == 'C1')].iloc[0]
R['go500_binom_p'] = float(binomtest(int(r500.hit), int(r500.n), r500.nulo / 100, alternative='greater').pvalue)
rb = EN[(EN.reg == 'B') & (EN.minuc == 500) & (EN.grupo == 'C1')].iloc[0]
R['mt500_binom_p'] = float(binomtest(int(rb.hit), int(rb.n), rb.nulo / 100, alternative='greater').pvalue)
R['go500_fatos'] = oA.fato.value_counts().astype(int).to_dict()

def ev_match(Eg, Oc, minuc=500, w=(-10, 5)):
    st = np.sort(Oc[Oc.uc >= minuc].ini.values.astype('datetime64[m]').astype('datetime64[ns]'))
    t = Eg.t.values
    return np.searchsorted(st, t + np.timedelta64(w[1], 'm'), side='right') > np.searchsorted(st, t + np.timedelta64(w[0], 'm'))

cov = {}
for reg in ['A', 'B']:
    for g in ['C1', 'C2', 'ambos']:
        Eg = E[E.grupo == g]; mm = ev_match(Eg, O[O.reg == reg])
        cov[f'{reg}_{g}'] = dict(eventos=int(mm.sum()), de=len(Eg), pct_assin=round(100 * Eg.n[mm].sum() / Eg.n.sum(), 1))
R['energia_cobertura'] = cov

# Detalhamento dos 6 registros de B >= 500 UC que coincidem com >= 10 quedas de C2
oB500 = O[(O.reg == 'B') & (O.uc >= 500)].copy()
oB500['c2_quedas'] = cnt(ts['C2'], oB500.ini.values)
oB500['c1_quedas'] = cnt(ts['C1'], oB500.ini.values)
b_hits = oB500[oB500.c2_quedas >= THR]
R['energia_episodios_B_C2'] = {
    'registros_aneel': int(len(b_hits)),
    'episodios_distintos': int(b_hits.ini.nunique()),
    'eventos_so_C2': int(cov['B_C2']['eventos']),
    'eventos_ambos': int(cov['B_ambos']['eventos']),
}

# ---------------------------------------------------------------- chuva (INMET)
def inmet(code):
    r = pd.read_csv(os.path.join(D, f'chuva_{code}_2022H1.csv'), parse_dates=['utc'])
    r['loc'] = r.utc - pd.Timedelta(hours=3)
    r.loc[r.precip_mm < 0, 'precip_mm'] = np.nan
    return r.set_index('loc').precip_mm.loc['2022-01-01':'2022-06-30 23:59']

chuva = {}
for code in ['estacao_municipio_B', 'estacao_proxima_65km', 'estacao_conferencia']:
    p = inmet(code); chuva[code] = {'completude_pct': round(100 * p.notna().mean(), 1)}
    if p.notna().mean() < .9: continue
    wet = (p >= .2).astype(float); wet[p.isna()] = np.nan
    win = wet.rolling(3, center=True, min_periods=1).max(); eh = E.t.dt.floor('h')
    obs = np.nanmean(win.reindex(eh).values)
    nul = [np.nanmean(win.reindex(eh + pd.Timedelta(days=k)).values) for k in SH]
    D_ = p.resample('D').sum(min_count=20).to_frame('mm')
    D_['ev'] = E.groupby(E.t.dt.floor('D')).size().reindex(D_.index, fill_value=0) > 0
    D_ = D_.dropna(); tb = pd.crosstab(D_.mm >= 5, D_.ev); tb2 = pd.crosstab(D_.mm >= .2, D_.ev)
    chuva[code].update(obs=round(100 * obs, 1), nulo=round(100 * np.mean(nul), 1), nulo_max=round(100 * np.max(nul), 1),
                       p_dia_chuva=round(tb.loc[True, True] / tb.loc[True].sum(), 2), p_dia_seco=round(tb.loc[False, True] / tb.loc[False].sum(), 2),
                       fisher_p=round(float(fisher_exact(tb.values)[1]), 3),
                       p_dia_02=round(tb2.loc[True, True] / tb2.loc[True].sum(), 2), p_dia_seco_02=round(tb2.loc[False, True] / tb2.loc[False].sum(), 2),
                       fisher_p_02=round(float(fisher_exact(tb2.values)[1]), 3))
R['chuva'] = chuva

# ---------------------------------------------------------------- descargas atmosféricas (GOES-16 GLM)
L = pd.read_csv(os.path.join(D, 'raios_glm_2022H1.csv'), parse_dates=['hora'])
def com_raio(times, rad, a=-30, b=5):
    tt = np.sort(L[L.dist_km <= rad].hora.values); t = np.asarray(times, dtype='datetime64[ns]')
    return (np.searchsorted(tt, t + np.timedelta64(b, 'm')) - np.searchsorted(tt, t + np.timedelta64(a, 'm'))) > 0

rai = {'flashes_25km': int((L.dist_km <= 25).sum()), 'flashes_50km': len(L)}
for rad in [25, 50]:
    for g in ['C1', 'C2', 'ambos', 'todos']:
        t = (E if g == 'todos' else E[E.grupo == g]).t.values
        obs_arr = com_raio(t, rad); obs = obs_arr.mean(); obs_h = int(obs_arr.sum())
        nul = []
        for k in SH:
            tsh = t + np.timedelta64(k, 'D'); tsh = tsh[dentro(tsh)]; nul.append(com_raio(tsh, rad).mean())
        hm = []
        for ti in t:
            cand = np.array([ti + np.timedelta64(k, 'D') for k in SH])
            cand = cand[dentro(cand)]
            hm.append(com_raio(cand, rad).astype(np.int8))
        mc_mean, mc_p = mc_perm_test(hm, obs_h)
        rai[f'{g}_{rad}km'] = dict(n=len(t), obs=100 * obs, nulo=100 * np.mean(nul), nulo_max=100 * np.max(nul),
                                   p_emp=(1 + sum(v >= obs for v in nul)) / (1 + len(nul)),
                                   nulo_mc=round(mc_mean, 2), p_mc=round(mc_p, 5))

for reg in ['A', 'B']:
    o = O[(O.reg == reg) & (O.uc >= 500)]; ds = o.fato.str.contains('descarga', case=False, na=False).values
    h = com_raio(o.ini.values, 25, -60, 5)
    h50 = com_raio(o.ini.values, 50, -60, 5)
    rai[f'aneel_{reg}'] = dict(n=len(o), com_raio=int(h.sum()), descarga=int(ds.sum()), descarga_com_raio=int(h[ds].sum()), outras_com_raio=int(h[~ds].sum()),
                               descarga_com_raio_50km=int(h50[ds].sum()),
                               descarga_dia_sem_raio_50km=int(sum(not (L.hora.dt.normalize() == pd.Timestamp(t).normalize()).any() for t in o.ini.values[ds])))

mA = ev_match(E[E.grupo == 'C1'], O[O.reg == 'A'], minuc=500)
rai['c1_eventos_energiaA'] = int(mA.sum()); rai['c1_eventos_energiaA_com_raio'] = int(com_raio(E[E.grupo == 'C1'].t.values[mA], 25).sum())

for g in ['C1', 'C2']:
    Eg = E[E.grupo == g]; en_m = ev_match(Eg, O[O.reg == 'A']) | ev_match(Eg, O[O.reg == 'B']); ra = com_raio(Eg.t.values, 25)
    rai[f'composicao_{g}'] = dict(de=len(Eg), energia=int(en_m.sum()), so_raio=int((ra & ~en_m).sum()), nenhum=int((~ra & ~en_m).sum()),
                                  pct_assin_so_raio=round(100 * Eg.n[ra & ~en_m].sum() / Eg.n.sum(), 1))
    esp = []
    for k in SH:
        tsh = Eg.t.values + np.timedelta64(k, 'D'); ok = dentro(tsh)
        esp.append(int((com_raio(tsh[ok], 25) & ~en_m[ok]).sum()) * len(Eg) / ok.sum())
    rai[f'composicao_{g}']['so_raio_esperado'] = round(float(np.mean(esp)), 1)

rai['flashes_25km_13a18h_pct'] = round(100 * L[L.dist_km <= 25].hora.dt.hour.between(13, 18).mean(), 1)
R['raios'] = rai

# Tempo de religamento por origem do evento em massa (evidência de interrupções momentâneas < 3 min)
d_mass = d[d.mass & d.religamento_s.notna() & (d.religamento_s >= 0)].copy()
d_mass['eid0'] = d_mass['bin'].map(bin_to_eid)
ev_med_rel = d_mass.groupby('eid0').religamento_s.median()
ev_pct3_rel = d_mass.groupby('eid0').religamento_s.apply(lambda s: 100 * (s <= 180).mean())
rel_ev = {}
for g in ['C1', 'C2']:
    Eg = E[E.grupo == g].copy()
    en_m = ev_match(Eg, O[O.reg == 'A']) | ev_match(Eg, O[O.reg == 'B'])
    ra_m = com_raio(Eg.t.values, 25)
    for cname, mask in [('energia', en_m), ('so_raio', ra_m & ~en_m), ('nenhum', ~ra_m & ~en_m)]:
        idx_e = Eg.index[mask]
        meds = ev_med_rel.reindex(idx_e).dropna()
        sub_d = d_mass[d_mass.eid0.isin(idx_e)].religamento_s
        if len(meds):
            rel_ev[f'{g}_{cname}'] = dict(
                eventos=int(len(meds)),
                mediana_das_medianas_min=round(float(meds.median() / 60.0), 2),
                quedas_ate_3min_pct=round(float(100 * (sub_d <= 180).mean()), 1),
                eventos_mediana_ate_5min_pct=round(float(100 * (meds <= 300).mean()), 1),
            )
R['religamento_eventos'] = rel_ev

# ---------------------------------------------------------------- tabelas LaTeX
def f1(x): return f'{x:.1f}'.replace('.', ',')
def f2(x): return f'{x:.2f}'.replace('.', ',')
MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun']
with open(os.path.join(OUT, 'tab_qp1.tex'), 'w', encoding='utf-8') as f:
    f.write('\\begin{tabular}{lrrrrrr}\n\\hline\nMês & Quedas & \\% em massa & Eventos & Quedas indiv. & Top 5\\% (\\%) & Gini \\\\\n\\hline\n')
    for r in Q1.itertuples():
        q_fmt = f'{r.quedas:,}'.replace(',', '.')
        qi_fmt = f'{r.quedas_ind:,}'.replace(',', '.')
        f.write(f'{MES[r.mes-1]} & {q_fmt} & {f1(r.pct_massa)} & {r.eventos} & {qi_fmt} & {f1(r.top5)} & {f2(r.gini)} \\\\\n')
    f.write('\\hline\n\\end{tabular}\n')

NM = {'persistencia': 'Dias com queda', 'contagem': 'Contagem de quedas', 'regras': 'Regras', 'iforest': 'Isolation Forest', 'aleatorio': 'Aleatório'}
with open(os.path.join(OUT, 'tab_qp3.tex'), 'w', encoding='utf-8') as f:
    f.write('\\begin{tabular}{lrrrrr}\n\\hline\nDetector & Precisão & Lift (IC 95\\%) & Cobertura & Precisão (novos) & Lift (novos) \\\\\n\\hline\n')
    q = Q3[Q3.K == K_MAIN].set_index(['alvo', 'det'])
    for det in DETS:
        a = q.loc[('dias10', det)]; b = q.loc[('novos', det)]
        ic_lo, ic_hi = rob[det]['lift_ic']
        f.write(f'{NM[det]} & {f2(a.prec)} & {f1(a.lift)} ({f1(ic_lo)}--{f1(ic_hi)}) & {f1(100*a.recall)}\\% & {f2(b.prec)} & {f1(b.lift)} \\\\\n')
    f.write('\\hline\n\\end{tabular}\n')

with open(os.path.join(OUT, 'tab_energia.tex'), 'w', encoding='utf-8') as f:
    f.write('\\begin{tabular}{llrrr}\n\\hline\nMunicípio & Grupo & Interrupções & Com $\\geq$10 quedas & Nulo (média / máx.) \\\\\n\\hline\n')
    for r in EN[EN.minuc == 500].itertuples():
        nm = 'A (conjunto exclusivo)' if r.reg == 'A' else 'B (conjuntos regionais)'
        f.write(f'{nm} & {r.grupo} & {r.n} & {r.hit} ({f1(r.pct)}\\%) & {f1(r.nulo)}\\% / {f1(r.nulo_max)}\\% \\\\\n')
    f.write('\\hline\n\\end{tabular}\n')

# ---------------------------------------------------------------- figuras acessíveis (P&B / daltônicos / vírgula decimal)
W1 = 3.3
pt_comma2 = FuncFormatter(lambda x, _: f'{x:.2f}'.replace('.', ','))

# Figura 1: Diagrama vetorial legível da visão geral do método
fig, ax = plt.subplots(figsize=(6.3, 2.25))
ax.set_xlim(0, 10.4); ax.set_ylim(0, 3.6); ax.axis('off')
def draw_box(x, y, w, h, text, fc='#f2f4f7', ec='#333333', lw=1.0, ls='-'):
    box = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.03,rounding_size=0.10', facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=8.3, family='sans-serif', linespacing=1.2)

draw_box(0.08, 1.25, 1.72, 1.1, 'Relatórios PPPoE\n(6 meses, PDF)')
draw_box(2.20, 1.25, 1.82, 1.1, 'Extração local\ne verificação\n(totais de rodapé)')
draw_box(4.42, 1.25, 1.92, 1.1, 'Pseudonimização\ne separação de\nrotinas (00:30, 05:00)')
draw_box(6.82, 2.52, 1.78, 0.92, 'QP1: massa\n× individuais', fc='#e6f2fa', ec=C_BLUE)
draw_box(6.82, 1.34, 1.78, 0.92, 'QP2: origem das\nquedas em massa', fc='#e6f2fa', ec=C_BLUE)
draw_box(6.82, 0.16, 1.78, 0.92, 'QP3: persistência\nsob orçamento K', fc='#e6f2fa', ec=C_BLUE)
draw_box(9.00, 1.34, 1.30, 0.92, 'ANEEL,\nINMET,\nGOES-16', fc='#fdf0e6', ec=C_ORANGE, ls='--')
draw_box(9.00, 0.16, 1.30, 0.92, 'Validação\nt → t+1', fc='#fdf0e6', ec=C_ORANGE, ls='--')

arrow_kw = dict(arrowstyle='->', color='#333333', lw=1.0, mutation_scale=10)
ax.annotate('', xy=(2.16, 1.80), xytext=(1.84, 1.80), arrowprops=arrow_kw)
ax.annotate('', xy=(4.38, 1.80), xytext=(4.06, 1.80), arrowprops=arrow_kw)
for yy in [2.98, 1.80, 0.62]:
    ax.annotate('', xy=(6.78, yy), xytext=(6.38, 1.80), arrowprops=arrow_kw)
ax.annotate('', xy=(7.71, 2.29), xytext=(7.71, 2.49), arrowprops=arrow_kw)
ax.annotate('', xy=(7.71, 1.11), xytext=(7.71, 1.31), arrowprops=arrow_kw)
ax.annotate('', xy=(8.63, 1.80), xytext=(8.97, 1.80), arrowprops=arrow_kw)
ax.annotate('', xy=(8.97, 0.62), xytext=(8.63, 0.62), arrowprops=arrow_kw)
fig.tight_layout(pad=0.08); fig.savefig(os.path.join(OUT, 'fig_metodo.pdf')); plt.close(fig)

# Figura 2(b): perfil horário das quedas, massa vs individuais
fig, ax = plt.subplots(figsize=(W1, 2.15))
for lab, msk, col, ls, mk in [('Em massa', d.mass, C_BLUE, '-', 'o'), ('Individuais', ~d.mass, C_ORANGE, '--', 's')]:
    hh = d[msk].fim.dt.hour.value_counts(normalize=True).sort_index() * 100
    ax.plot(hh.index, hh.values, color=col, linestyle=ls, label=lab, marker=mk, ms=3.0)
ax.set_xlabel('Hora do dia'); ax.set_ylabel('% das quedas'); ax.set_xticks(range(0, 24, 3)); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_horario.pdf')); plt.close(fig)

# Figura 2(a): ECDF do tamanho dos eventos por grupo (com vírgula decimal e estilos de linha distintos)
fig, ax = plt.subplots(figsize=(W1, 2.15))
for g, col, ls in [('C1', C_BLUE, '-'), ('C2', C_ORANGE, '--'), ('ambos', C_TEAL, '-.')]:
    v = np.sort(E[E.grupo == g].n.values)
    ax.step(v, np.arange(1, len(v) + 1) / len(v), where='post', color=col, linestyle=ls, label=f'{g} (n={len(v)})')
ax.set_xscale('log'); ax.yaxis.set_major_formatter(pt_comma2)
ax.set_xlabel('Assinantes derrubados por evento'); ax.set_ylabel('Fração acumulada')
ax.legend(frameon=True, facecolor='white', framealpha=0.88, edgecolor='none', loc='lower right', fontsize=7.6)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_eventos.pdf')); plt.close(fig)

# Figura 3: quedas por minuto em torno das interrupções do município A (>=500 UC) com janela [-5, +10] destacada
fig, ax = plt.subplots(figsize=(3.5, 2.15)); lags = np.arange(-30, 61)
ax.axvspan(-5, 10, color='#cccccc', alpha=0.30, label='Janela [−5, +10]')
for g, col, ls in [('C1', C_BLUE, '-'), ('C2', C_ORANGE, '--')]:
    y = [np.mean(cnt(ts[g], oA.ini.values, int(l), int(l) + 1)) for l in lags]
    ax.plot(lags, y, color=col, linestyle=ls, label=g)
ax.axvline(0, color=C_GRAY, lw=.8, ls=':'); ax.set_xlabel('Minutos desde o início da interrupção'); ax.set_ylabel('Quedas/min (média)')
ax.legend(frameon=False, fontsize=7.8)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_energia.pdf')); plt.close(fig)

# Figura suplementar: lift vs orçamento K
fig, ax = plt.subplots(figsize=(W1, 2.6)); q = Q3[Q3.alvo == 'dias10']
for det, col, ls, mk in [('persistencia', C_PURPLE, '-', 'o'), ('contagem', C_BLUE, '--', 's'), ('regras', C_ORANGE, '-.', '^'), ('iforest', C_TEAL, ':', 'd'), ('aleatorio', C_GRAY, '-', 'x')]:
    z = q[q.det == det]; ax.plot(z.K, z.lift, color=col, linestyle=ls, marker=mk, ms=3.5, label=NM[det])
ax.set_xlabel('Orçamento K (alertas/mês)'); ax.set_ylabel('Lift em t+1'); ax.set_xticks(KS); ax.set_ylim(0, None)
ax.legend(frameon=False, fontsize=7, ncol=2, loc='upper center', bbox_to_anchor=(0.5, -0.32))
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_lift.pdf')); plt.close(fig)

def conv(o):
    if isinstance(o, dict): return {str(k): conv(v) for k, v in o.items()}
    if isinstance(o, list): return [conv(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return o
json.dump(conv(R), open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('ok', R['sessoes'], R['pct_massa'], R['eventos'])
