"""Pipeline reprodutível do artigo (SBRC 2027).
Entrada: dados/ (versão pública pseudonimizada com sanitização Nível 1; ver README).
Saída: resultados/ (results.json, tabelas .tex, figuras .pdf).
Uso: python3 codigo/pipeline.py   (a partir da raiz do artefato)
"""
import os, sys, json
import numpy as np, pandas as pd
from collections import Counter
from scipy.stats import spearmanr, fisher_exact, binomtest, mannwhitneyu, poisson, t as tdist
from scipy.optimize import minimize
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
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
plt.rcParams.update({'pdf.fonttype': 42, 'ps.fonttype': 42, 'font.size': 9, 'font.family': 'serif',
                     'font.serif': ['Times New Roman', 'Nimbus Roman', 'DejaVu Serif'],
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e5e5e5', 'grid.linewidth': .6, 'lines.linewidth': 1.6})

# ---------------------------------------------------------------- dados
S = pd.read_csv(os.path.join(D, 'sessoes_pseudonimizadas_2022H1.csv.gz'), parse_dates=['inicio', 'fim'])
S['sid'] = pd.factorize(S.assinante)[0].astype(np.int32)
S['m'] = S.inicio.dt.month
S['hm_fim'] = S.fim.dt.strftime('%H:%M')
S_fim = S[S.fim.notna()].copy()
S_fim['m_fim'] = S_fim.fim.dt.month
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

# Coincidência pré-classificação entre C1 e C2 (detecção independente >=10 assin./2 min por grupo) (M8)
def _indep_ev(grp_name):
    bg = d[d.grupo == grp_name].groupby('bin').assinante.nunique()
    mb = bg[bg >= THR].reset_index(name='n')
    mb['eid'] = (mb.bin.diff().dt.total_seconds().fillna(1e9) > 60 * BIN_MIN).cumsum()
    return mb.groupby('eid').agg(t=('bin', 'min'), n=('n', 'max')).reset_index(drop=True)
E_c1_ind, E_c2_ind = _indep_ev('C1'), _indep_ev('C2')
_co10_c1 = int(sum(((E_c2_ind.t - t).abs() <= pd.Timedelta(minutes=10)).any() for t in E_c1_ind.t))
_co10_c2 = int(sum(((E_c1_ind.t - t).abs() <= pd.Timedelta(minutes=10)).any() for t in E_c2_ind.t))
_co2_c1 = int(sum(((E_c2_ind.t - t).abs() <= pd.Timedelta(minutes=2)).any() for t in E_c1_ind.t))
_dm_tmp = d[d.mass].copy(); _dm_tmp['eid0'] = _dm_tmp['bin'].map(bin_to_eid)
_nc1 = E.index.map(_dm_tmp[_dm_tmp.grupo == 'C1'].groupby('eid0').assinante.nunique()).fillna(0).astype(int)
_nc2 = E.index.map(_dm_tmp[_dm_tmp.grupo == 'C2'].groupby('eid0').assinante.nunique()).fillna(0).astype(int)
R['coincidencia_pre_classificacao'] = dict(
    eventos_indep_C1=int(len(E_c1_ind)), eventos_indep_C2=int(len(E_c2_ind)),
    coinc_10min_C1=_co10_c1, coinc_10min_C1_pct=round(100.0 * _co10_c1 / len(E_c1_ind), 1),
    coinc_10min_C2=_co10_c2, coinc_10min_C2_pct=round(100.0 * _co10_c2 / len(E_c2_ind), 1),
    coinc_2min_C1=_co2_c1,
    fundidos_ambos_ge10=int(((_nc1 >= THR) & (_nc2 >= THR)).sum()),
    fundidos_so_C1_ge10=int(((_nc1 >= THR) & (_nc2 < THR)).sum()),
    fundidos_so_C2_ge10=int(((_nc1 < THR) & (_nc2 >= THR)).sum()),
    fundidos_nenhum_sozinho_ge10=int(((_nc1 < THR) & (_nc2 < THR)).sum()),
)
E.to_csv(os.path.join(OUT, 'eventos.csv'), index=False)

# Composição de motivos de encerramento (A1) e sensibilidade ao limiar 80/20 (A4)
dm_all = d[d.mass].copy(); dm_all['eid0'] = dm_all['bin'].map(bin_to_eid)
ev_c_ct = pd.crosstab(dm_all['eid0'], dm_all['causa']).reindex(columns=INST, fill_value=0)
ev_c_ct['dom'] = ev_c_ct[INST].idxmax(axis=1)
nr_ev_ids = ev_c_ct.index[ev_c_ct['NAS-Reboot'] >= 10].tolist()
nr_details = []
for eid_nr in nr_ev_ids:
    sub_nr = dm_all[dm_all.eid0 == eid_nr]
    rn_nr = sub_nr.religamento_s.dropna(); rn_nr = rn_nr[rn_nr >= 0]
    nr_details.append(dict(eid=int(eid_nr), inicio=str(E.loc[eid_nr, 't']), grupo=str(E.loc[eid_nr, 'grupo']),
                           assinantes=int(E.loc[eid_nr, 'n']), quedas_nas_reboot=int((sub_nr.causa == 'NAS-Reboot').sum()),
                           reconexao_med_min=round(float(rn_nr.median() / 60.0), 1)))
R['causas_massa_vs_ind'] = {
    'massa': d[d.mass].causa.value_counts().astype(int).to_dict(),
    'individuais': d[~d.mass].causa.value_counts().astype(int).to_dict(),
    'eventos_causa_dominante': ev_c_ct['dom'].value_counts().astype(int).to_dict(),
    'eventos_nas_reboot': nr_details,
}
ur_05 = S[(S.causa == 'User-Request') & S.hm_fim.between('04:58', '05:05')].religamento_s.dropna()
ur_05 = ur_05[ur_05 >= 0]
R['rotina_0500_reconexao'] = dict(
    n=int(len(ur_05)), mediana_s=round(float(ur_05.median()), 1), mediana_min=round(float(ur_05.median() / 60.0), 2),
    iqr_s=[round(float(ur_05.quantile(0.25)), 1), round(float(ur_05.quantile(0.75)), 1)],
    ate_3min_pct=round(float(100 * (ur_05 <= 180).mean()), 1),
)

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

# ---------------------------------------------------------------- QP3 detectores e ablação (coorte comum U = act[m] ∩ act[m+1])
rng = np.random.default_rng(7)
def feats(m):
    F = pd.DataFrame(index=act[m]); x = d[(d.m == m) & ~d.mass]
    F['drops'] = x.groupby('assinante').size(); F['lc'] = x[x.causa == 'Lost-Carrier'].groupby('assinante').size()
    dd = x.groupby(['assinante', 'day']).size(); F['days'] = dd.groupby('assinante').size(); F['maxday'] = dd.groupby('assinante').max()
    F['short_ind'] = x[x.duracao_min < 5].groupby('assinante').size()
    sf = S_fim[S_fim.m_fim == m]
    rot = sf.hm_fim.between('04:58', '05:05') | sf.hm_fim.eq('23:59')
    F['ureq'] = sf[(sf.causa == 'User-Request') & ~rot].groupby('assinante').size()
    return F.fillna(0)
FE = {m: feats(m) for m in range(1, 7)}

span_check = []
for m in range(1, 7):
    m0 = pd.Timestamp(f'2022-{m:02d}-01')
    m1 = pd.Timestamp(f'2022-{m+1:02d}-01') if m < 6 else pd.Timestamp('2022-07-01')
    act_span = int(S_fim[(S_fim.inicio < m1) & (S_fim.fim >= m0)].assinante.nunique())
    span_check.append(dict(mes=m, act_ini=len(act[m]), act_span_fechada=act_span, extra_span=act_span - len(act[m])))

def detect(F, K, name):
    if name == 'aleatorio': return list(rng.choice(F.index, K, replace=False))
    if name == 'contagem': return list(F.drops.sort_values(ascending=False, kind='stable').index[:K])
    if name == 'persistencia':
        return list(F.sort_values(['days', 'drops'], ascending=False, kind='stable').index[:K])
    if name == 'regras':
        sc = 2 * (F.maxday >= 6) + (F.days >= 10) + (F.short_ind >= 10) + F.drops / 1e6
        sc = sc[sc >= 1]; return list(sc.sort_values(ascending=False, kind='stable').index[:K])
    if name == 'iforest':
        Xm = np.log1p(F[['drops', 'lc', 'days', 'maxday', 'short_ind', 'ureq']].values)
        sc = pd.Series(-IsolationForest(n_estimators=300, random_state=0).fit(Xm).score_samples(Xm), index=F.index)
        return list(sc.sort_values(ascending=False, kind='stable').index[:K])
    if name == 'iforest_5vars':
        Xm = np.log1p(F[['drops', 'lc', 'days', 'maxday', 'short_ind']].values)
        sc = pd.Series(-IsolationForest(n_estimators=300, random_state=0).fit(Xm).score_samples(Xm), index=F.index)
        return list(sc.sort_values(ascending=False, kind='stable').index[:K])

DETS = ['persistencia', 'contagem', 'regras', 'iforest', 'aleatorio']
ALL_DETS = DETS + ['iforest_5vars']
res = []
coorte_pares = []
for m in range(1, 6):
    U = np.intersect1d(act[m], act[m + 1])
    F = FE[m].loc[U]; Fn = FE[m + 1].loc[U]; N = len(U)
    coorte_pares.append(dict(par=f'{m}-{m+1}', ativos_t=len(act[m]), ativos_t1=len(act[m + 1]),
                             coorte_U=int(N), pct_U_t=round(100 * N / len(act[m]), 1)))
    targets = {'dias10': set(Fn[Fn.days >= 10].index),
               'top5': set(Fn.drops.sort_values(ascending=False, kind='stable').index[:int(np.ceil(.05 * N))])}
    top5t = set(F.drops.sort_values(ascending=False, kind='stable').index[:int(np.ceil(.05 * N))])
    targets['novos'] = targets['top5'] - top5t
    ranked_cache = {det: detect(F, N, det) for det in ALL_DETS if det != 'aleatorio'}
    for K in KS:
        for det in ALL_DETS:
            A = detect(F, K, 'aleatorio') if det == 'aleatorio' else ranked_cache[det][:K]
            for tn, T in targets.items():
                if tn == 'novos':
                    A2 = [a for a in ranked_cache[det] if a not in top5t][:K] if det != 'aleatorio' else list(rng.choice(sorted(set(U) - top5t), K, replace=False))
                    prev = len(T) / (N - len(top5t)); hits = sum(a in T for a in A2)
                else:
                    prev = len(T) / N; hits = sum(a in T for a in A)
                res.append(dict(t=m, K=K, det=det, alvo=tn, prec=hits / K, prev=prev, lift=hits / K / prev, recall=hits / max(1, len(T))))

Q3_all = pd.DataFrame(res).groupby(['alvo', 'K', 'det'])[['prec', 'prev', 'lift', 'recall']].mean().reset_index()
Q3 = Q3_all[Q3_all.det.isin(DETS)].copy()
Q3.to_csv(os.path.join(OUT, 'qp3_detectores.csv'), index=False)
R['qp3'] = Q3.round(3).to_dict('records')
R['qp3_coorte'] = {'pares': coorte_pares, 'sessoes_virada_mes': span_check}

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
    rob[det] = dict(lift_min=float(z.lift.min()), lift_max=float(z.lift.max()), prec=hits / n, prec_ic=[lo, hi], lift_ic=[lo / pv, hi / pv])
w = pk.pivot(index='t', columns='det', values='lift')
R['qp3_pares'] = w[ALL_DETS].round(2).reset_index().to_dict('records')
rob['contagem_vence_todos_pares'] = {o: int((w.contagem > w[o]).sum()) for o in ['persistencia', 'regras', 'iforest', 'iforest_5vars', 'aleatorio']}
rob['persistencia_vence_contagem_pares'] = int((w.persistencia > w.contagem).sum())

def sinal_binom(s_a, s_b):
    df_s = s_a - s_b
    wins = int((df_s > 0).sum()); losses = int((df_s < 0).sum()); ties = int((df_s == 0).sum())
    n_nz = wins + losses
    p1 = float(binomtest(wins, n_nz, 0.5, alternative='greater').pvalue) if n_nz else 1.0
    p2 = float(binomtest(wins, n_nz, 0.5, alternative='two-sided').pvalue) if n_nz else 1.0
    return dict(vitorias=wins, derrotas=losses, empates=ties, p_unilateral=round(p1, 5), p_bilateral=round(p2, 5))

rob['testes_sinal'] = {
    'persistencia_vs_contagem': sinal_binom(w.persistencia, w.contagem),
    'contagem_vs_iforest_5vars': sinal_binom(w.contagem, w.iforest_5vars),
    'contagem_vs_regras': sinal_binom(w.contagem, w.regras),
}
rob['sinal_p_unilateral'] = rob['testes_sinal']['persistencia_vs_contagem']['p_unilateral']
rob['sinal_p_bilateral'] = rob['testes_sinal']['persistencia_vs_contagem']['p_bilateral']

seeds = []
for sd in range(10):
    ls = []
    for m in range(1, 6):
        U = np.intersect1d(act[m], act[m + 1])
        F = FE[m].loc[U]; Fn = FE[m + 1].loc[U]; T = set(Fn[Fn.days >= 10].index)
        Xm = np.log1p(F[['drops', 'lc', 'days', 'maxday', 'short_ind', 'ureq']].values)
        sc = pd.Series(-IsolationForest(n_estimators=300, random_state=sd).fit(Xm).score_samples(Xm), index=F.index)
        A = sc.sort_values(ascending=False, kind='stable').index[:K_MAIN]; ls.append(sum(a in T for a in A) / K_MAIN / (len(T) / len(Fn)))
    seeds.append(np.mean(ls))
rob['iforest_sementes'] = dict(media=float(np.mean(seeds)), min=float(np.min(seeds)), max=float(np.max(seeds)))

dg = []
for m in range(1, 6):
    U = np.intersect1d(act[m], act[m + 1])
    F = FE[m].loc[U]; Ac = set(detect(F, K_MAIN, 'contagem')); Ai = set(detect(F, K_MAIN, 'iforest'))
    so_if = F.loc[sorted(Ai - Ac)]; so_c = F.loc[sorted(Ac - Ai)]
    dg.append(dict(n_so_if=len(so_if), if_drops=so_if.drops.median(), if_days=so_if.days.median(), if_ureq=so_if.ureq.median(), if_short=so_if.short_ind.median(),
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

# Cluster bootstrap por assinante (B=2.000) para IC 95% de lift na QP3 (B6)
rng_boot = np.random.default_rng(42)
all_subs_u = np.array(sorted({s for m in range(1, 6) for s in np.intersect1d(act[m], act[m + 1])}))
sub_to_j = {s: j for j, s in enumerate(all_subs_u)}
n_sub_u = len(all_subs_u)
in_U_m = np.zeros((5, n_sub_u), dtype=np.int8)
in_T_m = np.zeros((5, n_sub_u), dtype=np.int8)
in_det_m = {det: np.zeros((5, n_sub_u), dtype=np.int8) for det in ALL_DETS}
rng_al_b = np.random.default_rng(7)
for p_i, m in enumerate(range(1, 6)):
    U = np.intersect1d(act[m], act[m + 1])
    F = FE[m].loc[U]; Fn = FE[m + 1].loc[U]
    T = set(Fn[Fn.days >= 10].index)
    for s in U:
        j = sub_to_j[s]; in_U_m[p_i, j] = 1
        if s in T: in_T_m[p_i, j] = 1
    for det in ALL_DETS:
        A_d = list(rng_al_b.choice(U, K_MAIN, replace=False)) if det == 'aleatorio' else detect(F, K_MAIN, det)
        for s in A_d: in_det_m[det][p_i, sub_to_j[s]] = 1

B_BOOT = 2000
boot_lifts = {det: [] for det in ALL_DETS}
boot_diff_pc = []
for _ in range(B_BOOT):
    w_s = np.bincount(rng_boot.integers(0, n_sub_u, size=n_sub_u), minlength=n_sub_u)
    prevs = [(in_T_m[p_i] * w_s).sum() / max(1, (in_U_m[p_i] * w_s).sum()) for p_i in range(5)]
    vals_b = {}
    for det in ALL_DETS:
        ls = []
        for p_i in range(5):
            na = (in_det_m[det][p_i] * w_s).sum()
            nh = ((in_det_m[det][p_i] & in_T_m[p_i]) * w_s).sum()
            if na > 0 and prevs[p_i] > 0: ls.append((nh / na) / prevs[p_i])
        vals_b[det] = float(np.mean(ls))
        boot_lifts[det].append(vals_b[det])
    boot_diff_pc.append(vals_b['persistencia'] - vals_b['contagem'])

boot_summary = {}
for det in ALL_DETS:
    arr = np.asarray(boot_lifts[det])
    boot_summary[det] = [round(float(np.percentile(arr, 2.5)), 2), round(float(np.percentile(arr, 97.5)), 2)]
    rob[det]['lift_boot_ic'] = boot_summary[det]
arr_d = np.asarray(boot_diff_pc)
boot_summary['diff_persistencia_menos_contagem'] = dict(
    ic95=[round(float(np.percentile(arr_d, 2.5)), 2), round(float(np.percentile(arr_d, 97.5)), 2)],
    p_maior_zero=round(float((arr_d > 0).mean()), 4),
)
rob['cluster_bootstrap_B2000'] = boot_summary

# Linha de base supervisionada simples: Regressão Logística (treino temporal t-1->t, teste t->t+1; 4 pares) (A2)
COLS6 = ['drops', 'lc', 'days', 'maxday', 'short_ind', 'ureq']
lr_rows = []
for m in range(2, 6):
    U_tr = np.intersect1d(act[m - 1], act[m])
    X_tr = np.log1p(FE[m - 1].loc[U_tr][COLS6].values)
    y_tr_d10 = (FE[m].loc[U_tr]['days'] >= 10).astype(int).values
    top5_tr0 = set(FE[m - 1].loc[U_tr]['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U_tr)))])
    top5_tr1 = set(FE[m].loc[U_tr]['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U_tr)))])
    y_tr_nov = np.array([1 if (s in top5_tr1 and s not in top5_tr0) else 0 for s in U_tr])
    mask_nov_tr = np.array([s not in top5_tr0 for s in U_tr])

    U_te = np.intersect1d(act[m], act[m + 1])
    F_te = FE[m].loc[U_te]; Fn_te = FE[m + 1].loc[U_te]
    X_te = np.log1p(F_te[COLS6].values)
    T_d10 = set(Fn_te[Fn_te.days >= 10].index)
    top5_te0 = set(F_te['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U_te)))])
    top5_te1 = set(Fn_te['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U_te)))])
    T_nov = top5_te1 - top5_te0

    sc1 = StandardScaler().fit(X_tr)
    p1 = pd.Series(LogisticRegression(max_iter=1000).fit(sc1.transform(X_tr), y_tr_d10).predict_proba(sc1.transform(X_te))[:, 1], index=U_te)
    A_lr1 = p1.sort_values(ascending=False, kind='stable').index[:K_MAIN]
    A_pe1 = F_te.sort_values(['days', 'drops'], ascending=False, kind='stable').index[:K_MAIN]
    A_cn1 = F_te['drops'].sort_values(ascending=False, kind='stable').index[:K_MAIN]

    sc2 = StandardScaler().fit(X_tr[mask_nov_tr])
    p2 = pd.Series(LogisticRegression(max_iter=1000).fit(sc2.transform(X_tr[mask_nov_tr]), y_tr_nov[mask_nov_tr]).predict_proba(sc2.transform(X_te))[:, 1], index=U_te)
    A_lr2 = [s for s in p2.sort_values(ascending=False, kind='stable').index if s not in top5_te0][:K_MAIN]
    A_pe2 = [s for s in F_te.sort_values(['days', 'drops'], ascending=False, kind='stable').index if s not in top5_te0][:K_MAIN]
    A_cn2 = [s for s in F_te['drops'].sort_values(ascending=False, kind='stable').index if s not in top5_te0][:K_MAIN]

    pv1 = len(T_d10) / len(U_te); pv2 = len(T_nov) / (len(U_te) - len(top5_te0))
    lr_rows.append(dict(
        par=f'{m}-{m+1}',
        lr_prec=sum(s in T_d10 for s in A_lr1) / K_MAIN, lr_lift=sum(s in T_d10 for s in A_lr1) / K_MAIN / pv1,
        lr_rec=sum(s in T_d10 for s in A_lr1) / max(1, len(T_d10)),
        per_lift=sum(s in T_d10 for s in A_pe1) / K_MAIN / pv1, cnt_lift=sum(s in T_d10 for s in A_cn1) / K_MAIN / pv1,
        lr_nov_prec=sum(s in T_nov for s in A_lr2) / K_MAIN, lr_nov_lift=sum(s in T_nov for s in A_lr2) / K_MAIN / pv2,
        per_nov_lift=sum(s in T_nov for s in A_pe2) / K_MAIN / pv2, cnt_nov_lift=sum(s in T_nov for s in A_cn2) / K_MAIN / pv2,
    ))
LDF = pd.DataFrame(lr_rows)
R['qp3_logreg_4pares'] = {
    'pares': LDF.round(3).to_dict('records'),
    'media': {k: round(float(LDF[k].mean()), 3) for k in LDF.columns if k != 'par'},
}

# Tabela unificada nos mesmos 4 pares (fev-jun, K=120) com cluster bootstrap IC 95% (B=2.000) para TODOS os 7 métodos (M6/B3)
METH4 = ['persistencia', 'logreg', 'contagem', 'iforest_5vars', 'regras', 'iforest', 'aleatorio']
all_subs4 = np.array(sorted({s for m in range(2, 6) for s in np.intersect1d(act[m], act[m + 1])}))
sub_j4 = {s: j for j, s in enumerate(all_subs4)}
ns4 = len(all_subs4)
inU4 = np.zeros((4, ns4), dtype=np.int8); inUn4 = np.zeros((4, ns4), dtype=np.int8)
inTd4 = np.zeros((4, ns4), dtype=np.int8); inTn4 = np.zeros((4, ns4), dtype=np.int8)
inDet_d4 = {k: np.zeros((4, ns4), dtype=np.int8) for k in METH4}
inDet_n4 = {k: np.zeros((4, ns4), dtype=np.int8) for k in METH4}
pt4 = {k: {'d_prec': [], 'd_lift': [], 'd_rec': [], 'n_prec': [], 'n_lift': []} for k in METH4}
rng_al4 = np.random.default_rng(7)
for pi, m in enumerate(range(2, 6)):
    U_tr = np.intersect1d(act[m - 1], act[m])
    X_tr = np.log1p(FE[m - 1].loc[U_tr][COLS6].values)
    y_tr_d = (FE[m].loc[U_tr]['days'] >= 10).astype(int).values
    t5_tr0 = set(FE[m - 1].loc[U_tr]['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U_tr)))])
    t5_tr1 = set(FE[m].loc[U_tr]['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U_tr)))])
    y_tr_n = np.array([1 if (s in t5_tr1 and s not in t5_tr0) else 0 for s in U_tr])
    msk_n = np.array([s not in t5_tr0 for s in U_tr])
    U = np.intersect1d(act[m], act[m + 1])
    F = FE[m].loc[U]; Fn = FE[m + 1].loc[U]; X_te = np.log1p(F[COLS6].values)
    Td = set(Fn[Fn.days >= 10].index)
    t50 = set(F['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U)))])
    t51 = set(Fn['drops'].sort_values(ascending=False, kind='stable').index[:int(np.ceil(0.05 * len(U)))])
    Tn = t51 - t50
    for s in U:
        j = sub_j4[s]; inU4[pi, j] = 1
        if s in Td: inTd4[pi, j] = 1
        if s not in t50:
            inUn4[pi, j] = 1
            if s in Tn: inTn4[pi, j] = 1
    sc1 = StandardScaler().fit(X_tr)
    p1 = pd.Series(LogisticRegression(max_iter=1000).fit(sc1.transform(X_tr), y_tr_d).predict_proba(sc1.transform(X_te))[:, 1], index=U)
    sc2 = StandardScaler().fit(X_tr[msk_n])
    p2 = pd.Series(LogisticRegression(max_iter=1000).fit(sc2.transform(X_tr[msk_n]), y_tr_n[msk_n]).predict_proba(sc2.transform(X_te))[:, 1], index=U)
    pvd = len(Td) / len(U); pvn = len(Tn) / (len(U) - len(t50))
    for det in METH4:
        if det == 'logreg':
            Ad = list(p1.sort_values(ascending=False, kind='stable').index[:K_MAIN])
            An = [s for s in p2.sort_values(ascending=False, kind='stable').index if s not in t50][:K_MAIN]
        elif det == 'aleatorio':
            Ad = list(rng_al4.choice(U, K_MAIN, replace=False))
            An = list(rng_al4.choice(sorted(set(U) - t50), K_MAIN, replace=False))
        else:
            rk = detect(F, len(U), det)
            Ad = rk[:K_MAIN]; An = [s for s in rk if s not in t50][:K_MAIN]
        for s in Ad: inDet_d4[det][pi, sub_j4[s]] = 1
        for s in An: inDet_n4[det][pi, sub_j4[s]] = 1
        hd = sum(s in Td for s in Ad); hn = sum(s in Tn for s in An)
        pt4[det]['d_prec'].append(hd / K_MAIN); pt4[det]['d_lift'].append((hd / K_MAIN) / pvd); pt4[det]['d_rec'].append(hd / len(Td))
        pt4[det]['n_prec'].append(hn / K_MAIN); pt4[det]['n_lift'].append((hn / K_MAIN) / pvn)

rng_b4 = np.random.default_rng(42)
bd4 = {k: [] for k in METH4}; bn4 = {k: [] for k in METH4}
diff_p_lr4 = []; diff_p_c4 = []
for _ in range(B_BOOT):
    w4 = np.bincount(rng_b4.integers(0, ns4, size=ns4), minlength=ns4)
    pvd_b = [(inTd4[pi] * w4).sum() / max(1, (inU4[pi] * w4).sum()) for pi in range(4)]
    pvn_b = [(inTn4[pi] * w4).sum() / max(1, (inUn4[pi] * w4).sum()) for pi in range(4)]
    vd4 = {}
    for det in METH4:
        ld4, ln4 = [], []
        for pi in range(4):
            na = (inDet_d4[det][pi] * w4).sum(); nh = ((inDet_d4[det][pi] & inTd4[pi]) * w4).sum()
            if na > 0 and pvd_b[pi] > 0: ld4.append((nh / na) / pvd_b[pi])
            na2 = (inDet_n4[det][pi] * w4).sum(); nh2 = ((inDet_n4[det][pi] & inTn4[pi]) * w4).sum()
            if na2 > 0 and pvn_b[pi] > 0: ln4.append((nh2 / na2) / pvn_b[pi])
        vd4[det] = float(np.mean(ld4))
        bd4[det].append(vd4[det]); bn4[det].append(float(np.mean(ln4)))
    diff_p_lr4.append(vd4['persistencia'] - vd4['logreg'])
    diff_p_c4.append(vd4['persistencia'] - vd4['contagem'])

q3_4p = {}
for det in METH4:
    q3_4p[det] = dict(
        prec=round(float(np.mean(pt4[det]['d_prec'])), 3),
        lift=round(float(np.mean(pt4[det]['d_lift'])), 2),
        lift_ic95=[round(float(np.percentile(bd4[det], 2.5)), 2), round(float(np.percentile(bd4[det], 97.5)), 2)],
        recall=round(float(np.mean(pt4[det]['d_rec'])), 3),
        nov_prec=round(float(np.mean(pt4[det]['n_prec'])), 3),
        nov_lift=round(float(np.mean(pt4[det]['n_lift'])), 2),
        nov_lift_ic95=[round(float(np.percentile(bn4[det], 2.5)), 2), round(float(np.percentile(bn4[det], 97.5)), 2)],
    )
q3_4p['diff_persistencia_menos_logreg'] = dict(
    ic95=[round(float(np.percentile(diff_p_lr4, 2.5)), 2), round(float(np.percentile(diff_p_lr4, 97.5)), 2)],
    p_maior_zero=round(float((np.asarray(diff_p_lr4) > 0).mean()), 4),
)
q3_4p['diff_persistencia_menos_contagem'] = dict(
    ic95=[round(float(np.percentile(diff_p_c4, 2.5)), 2), round(float(np.percentile(diff_p_c4, 97.5)), 2)],
    p_maior_zero=round(float((np.asarray(diff_p_c4) > 0).mean()), 4),
)
sub_grp_first = S.groupby('assinante').grupo.first()
q3_4p['frac_C2_base_pct'] = round(100.0 * float((sub_grp_first == 'C2').mean()), 1)
q3_4p['frac_C2_dias10_media_pct'] = round(100.0 * float(np.mean([(sub_grp_first.loc[FE[m][FE[m].days >= 10].index] == 'C2').mean() for m in range(1, 7)])), 1)
R['qp3_4pares_unificado'] = q3_4p

# Sensibilidade M1: QP3 excluindo assinantes-mês com reconexão mediana individual >= 4 h (desligamento voluntário)
med_ind_ms = d_ind.groupby(['m', 'assinante']).religamento_s.median()
q3_f4_rows = {det: [] for det in ['persistencia', 'logreg', 'contagem', 'iforest_5vars']}
for m in range(2, 6):
    vol_t = {s for (mm, s), v in med_ind_ms.items() if mm == m and v >= 14400}
    vol_t1 = {s for (mm, s), v in med_ind_ms.items() if mm == m + 1 and v >= 14400}
    vol_tr = {s for (mm, s), v in med_ind_ms.items() if mm == m - 1 and v >= 14400}
    U_tr = [s for s in np.intersect1d(act[m - 1], act[m]) if s not in vol_tr]
    X_tr = np.log1p(FE[m - 1].loc[U_tr][COLS6].values)
    y_tr = np.array([1 if (FE[m].loc[s, 'days'] >= 10 and s not in vol_t) else 0 for s in U_tr])
    U_te = [s for s in np.intersect1d(act[m], act[m + 1]) if s not in vol_t]
    F_te = FE[m].loc[U_te]; Fn_te = FE[m + 1].loc[U_te]
    Td_f = {s for s in Fn_te[Fn_te.days >= 10].index if s not in vol_t1}
    pvd_f = len(Td_f) / len(U_te)
    sc_f = StandardScaler().fit(X_tr)
    p_lr_f = pd.Series(LogisticRegression(max_iter=1000).fit(sc_f.transform(X_tr), y_tr).predict_proba(sc_f.transform(np.log1p(F_te[COLS6].values)))[:, 1], index=U_te)
    for det in q3_f4_rows:
        A_f = list(p_lr_f.sort_values(ascending=False, kind='stable').index[:K_MAIN]) if det == 'logreg' else detect(F_te, K_MAIN, det)
        hd_f = sum(s in Td_f for s in A_f)
        q3_f4_rows[det].append((hd_f / K_MAIN, (hd_f / K_MAIN) / pvd_f))
R['qp3_filtro_4h'] = {det: dict(prec=round(float(np.mean([x[0] for x in vals])), 3), lift=round(float(np.mean([x[1] for x in vals])), 2)) for det, vals in q3_f4_rows.items()}
R['qp3_robustez'] = rob

# ---------------------------------------------------------------- QP2 energia (ANEEL) + Monte Carlo em blocos diários (B=10.000)
O = pd.read_csv(os.path.join(D, 'energia_interrupcoes_2022H1.csv'), parse_dates=['inicio']).rename(columns={'inicio': 'ini'})
O['reg'] = O.municipio
O = O[O.tipo.str.startswith('N')]   # não programadas
FUSO_B_H = 1
O0 = O.copy()
O.loc[O.reg == 'B', 'ini'] = O.loc[O.reg == 'B', 'ini'] + pd.Timedelta(hours=FUSO_B_H)
R['aneel_ordens'] = O.groupby('reg').size().astype(int).to_dict()
ts = {g: np.sort(d[d.grupo == g].fim.values) for g in ['C1', 'C2']}

pre_subs = {}
mass_bins_map = {}
for g in ['C1', 'C2']:
    df_g = d[d.grupo == g]
    ord_i = np.argsort(df_g.fim.values)
    pre_subs[g] = (df_g.fim.values[ord_i], df_g.sid.values[ord_i])
    bm = df_g.groupby('bin').assinante.nunique()
    mass_bins_map[g] = np.sort(bm[bm >= THR].index.values)

def cnt(t, t0, a=-5, b=10):
    t0 = np.asarray(t0, dtype='datetime64[m]').astype('datetime64[ns]')
    return np.searchsorted(t, t0 + np.timedelta64(b, 'm'), side='left') - np.searchsorted(t, t0 + np.timedelta64(a, 'm'))

def distinct_subs_cnt(g, t0_arr, a=-5, b=10):
    t_arr, sub_arr = pre_subs[g]
    t0_ns = np.asarray(t0_arr, dtype='datetime64[m]').astype('datetime64[ns]')
    lo = np.searchsorted(t_arr, t0_ns + np.timedelta64(a, 'm'), side='left')
    hi = np.searchsorted(t_arr, t0_ns + np.timedelta64(b, 'm'), side='left')
    return np.array([len(set(sub_arr[lo[i]:hi[i]].tolist())) if hi[i] > lo[i] else 0 for i in range(len(t0_ns))], dtype=np.int32)

def distinct_subs_hit(g, t0_arr, a=-5, b=10, thr=THR):
    t_arr, sub_arr = pre_subs[g]
    t0_ns = np.asarray(t0_arr, dtype='datetime64[m]').astype('datetime64[ns]')
    lo = np.searchsorted(t_arr, t0_ns + np.timedelta64(a, 'm'), side='left')
    hi = np.searchsorted(t_arr, t0_ns + np.timedelta64(b, 'm'), side='left')
    return np.array([1 if (hi[i] - lo[i] >= thr and len(set(sub_arr[lo[i]:hi[i]].tolist())) >= thr) else 0 for i in range(len(t0_ns))], dtype=np.int8)

def bin2m_mass_hit(g, t0_arr, a=-5, b=10):
    mb = mass_bins_map[g]
    t0_ns = np.asarray(t0_arr, dtype='datetime64[m]').astype('datetime64[ns]')
    lo = np.searchsorted(mb, t0_ns + np.timedelta64(a, 'm'), side='left')
    hi = np.searchsorted(mb, t0_ns + np.timedelta64(b, 'm'), side='left')
    return (hi > lo).astype(np.int8)

SH = [k for k in range(-15, 16) if k]
B_MC = 10000
rng_mc = np.random.default_rng(42)

def day_cluster_mc(times, eval_fn):
    # Permutação Monte Carlo em blocos diários: todos os registros do mesmo dia recebem o mesmo deslocamento Δd
    times = np.asarray(times, dtype='datetime64[ns]')
    obs = eval_fn(times); obs_h = int(obs.sum())
    days = times.astype('datetime64[D]'); udays = np.unique(days)
    all_t = np.concatenate([times + np.timedelta64(int(k), 'D') for k in SH])
    all_hits = eval_fn(all_t).reshape(len(SH), len(times))
    all_ok = dentro(all_t).reshape(len(SH), len(times))
    nul = [float(all_hits[idx_k, all_ok[idx_k]].mean()) for idx_k in range(len(SH))]
    day_hit_lists = []
    for ud in udays:
        msk = (days == ud)
        valid_k = all_ok[:, msk].all(axis=1)
        vals = all_hits[valid_k][:, msk].sum(axis=1)
        day_hit_lists.append(vals.astype(np.int32))
    lengths = np.array([len(v) for v in day_hit_lists])
    padded = np.zeros((len(udays), int(lengths.max())), dtype=np.int32)
    for i, v in enumerate(day_hit_lists): padded[i, :len(v)] = v
    idx = (rng_mc.random((B_MC, len(udays))) * lengths).astype(int)
    sim_hits = padded[np.arange(len(udays)), idx].sum(axis=1)
    p_emp = (1 + sum(v >= (obs_h / len(times)) for v in nul)) / (1 + len(nul))
    return dict(obs_h=obs_h, n=len(times), n_dias=len(udays),
                pct=100.0 * obs_h / len(times),
                nulo=100.0 * float(np.mean(nul)), nulo_max=100.0 * float(np.max(nul)), p_emp=float(p_emp),
                nulo_mc=round(float(100.0 * sim_hits.mean() / len(times)), 2),
                p_mc=round(float((1 + (sim_hits >= obs_h).sum()) / (1 + B_MC)), 5))

en = []
for reg in ['A', 'B']:
    for minuc in [200, 500, 1000]:
        t0 = O[(O.reg == reg) & (O.uc >= minuc)].ini.values
        for g in ['C1', 'C2']:
            st1 = day_cluster_mc(t0, lambda tt, gp=g: distinct_subs_hit(gp, tt))
            st2 = day_cluster_mc(t0, lambda tt, gp=g: bin2m_mass_hit(gp, tt))
            en.append(dict(reg=reg, minuc=minuc, grupo=g, n=st1['n'], n_dias=st1['n_dias'],
                           hit=st1['obs_h'], pct=st1['pct'], nulo=st1['nulo'], nulo_max=st1['nulo_max'],
                           p_emp=st1['p_emp'], nulo_mc=st1['nulo_mc'], p_mc=st1['p_mc'],
                           hit_bin2m=st2['obs_h'], pct_bin2m=round(st2['pct'], 1),
                           nulo_bin2m_mc=st2['nulo_mc'], p_bin2m_mc=st2['p_mc']))
EN = pd.DataFrame(en)

# varredura de defasagem (-2 a +2 h), >= 500 UC (assinantes distintos >= 10)
var = []
for reg in ['A', 'B']:
    o = O0[(O0.reg == reg) & (O0.uc >= 500)]
    for lag in [-2, -1, 0, 1, 2]:
        t0 = o.ini.values + np.timedelta64(lag, 'h')
        var.append(dict(reg=reg, defasagem_h=lag, **{g: int(distinct_subs_hit(g, t0).sum()) for g in ['C1', 'C2']}, n=len(o)))
R['fuso_varredura'] = var

oA = O[(O.reg == 'A') & (O.uc >= 500)]
R['janela_A_-15_10'] = dict(hit=int(distinct_subs_hit('C1', oA.ini.values, -15, 10).sum()), n=len(oA))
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
        cov[f'{reg}_{g}'] = dict(eventos=int(mm.sum()), de=len(Eg), pct_volume_picos=round(100 * Eg.n[mm].sum() / Eg.n.sum(), 1))
R['energia_cobertura'] = cov

# Detalhamento dos 6 registros de B >= 500 UC que coincidem com >= 10 assinantes distintos de C2
oB500 = O[(O.reg == 'B') & (O.uc >= 500)].copy()
oB500['c2_assin'] = distinct_subs_cnt('C2', oB500.ini.values)
oB500['c1_assin'] = distinct_subs_cnt('C1', oB500.ini.values)
b_hits = oB500[oB500.c2_assin >= THR]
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
L_rad = {rad: np.sort(L[L.dist_km <= rad].hora.values) for rad in [25, 50]}
def com_raio(times, rad, a=-30, b=5):
    tt = L_rad[rad]; t = np.asarray(times, dtype='datetime64[ns]')
    return ((np.searchsorted(tt, t + np.timedelta64(b, 'm')) - np.searchsorted(tt, t + np.timedelta64(a, 'm'))) > 0).astype(np.int8)

rai = {'flashes_25km': int((L.dist_km <= 25).sum()), 'flashes_50km': len(L)}
for rad in [25, 50]:
    for g in ['C1', 'C2', 'ambos', 'todos']:
        t = (E if g == 'todos' else E[E.grupo == g]).t.values
        st_win = day_cluster_mc(t, lambda tt, r=rad: com_raio(tt, r, -30, 5))
        st_ant = day_cluster_mc(t, lambda tt, r=rad: com_raio(tt, r, -30, 0))
        rai[f'{g}_{rad}km'] = dict(n=st_win['n'], n_dias=st_win['n_dias'], hit=st_win['obs_h'],
                                   obs=st_win['pct'], nulo=st_win['nulo'], nulo_max=st_win['nulo_max'],
                                   p_emp=st_win['p_emp'], nulo_mc=st_win['nulo_mc'], p_mc=st_win['p_mc'],
                                   hit_ant=st_ant['obs_h'], obs_ant=round(st_ant['pct'], 1),
                                   nulo_ant_mc=st_ant['nulo_mc'], p_ant_mc=st_ant['p_mc'])

# Correções de Holm e Benjamini-Hochberg sobre todos os 20 testes primários da QP2 (12 energia + 8 relâmpagos)
def holm_adjust(pvals):
    pv = np.asarray(pvals, float); m = len(pv); order = np.argsort(pv)
    out = np.empty(m)
    for rank, idx in enumerate(order): out[idx] = min(1.0, (m - rank) * pv[idx])
    for i in range(1, m): out[order[i]] = max(out[order[i]], out[order[i - 1]])
    return out

def bh_adjust(pvals):
    pv = np.asarray(pvals, float); m = len(pv); order = np.argsort(pv)
    out = np.empty(m)
    for rank, idx in enumerate(order): out[idx] = min(1.0, m / (rank + 1) * pv[idx])
    for i in range(m - 2, -1, -1): out[order[i]] = min(out[order[i]], out[order[i + 1]])
    return out

mt_keys = [('energia', i) for i in range(len(EN))] + [('raios', f'{g}_{rad}km') for rad in [25, 50] for g in ['C1', 'C2', 'ambos', 'todos']]
mt_p = [EN.loc[idx, 'p_mc'] if kind == 'energia' else rai[idx]['p_mc'] for kind, idx in mt_keys]
mt_holm = holm_adjust(mt_p); mt_bh = bh_adjust(mt_p)
EN['p_holm'] = 1.0; EN['p_bh'] = 1.0
mt_summary = []
for (kind, idx), p_raw, ph, pb in zip(mt_keys, mt_p, mt_holm, mt_bh):
    ph_r = round(float(ph), 5); pb_r = round(float(pb), 5)
    if kind == 'energia':
        EN.loc[idx, 'p_holm'] = ph_r; EN.loc[idx, 'p_bh'] = pb_r
        nm = f"energia_{EN.loc[idx,'reg']}_{EN.loc[idx,'minuc']}_{EN.loc[idx,'grupo']}"
    else:
        rai[idx]['p_holm'] = ph_r; rai[idx]['p_bh'] = pb_r
        nm = f"raios_{idx}"
    mt_summary.append(dict(teste=nm, p_mc=round(float(p_raw), 5), p_holm=ph_r, p_bh=pb_r))

EN.to_csv(os.path.join(OUT, 'energia.csv'), index=False)
R['energia'] = EN.round({'pct': 1, 'nulo': 1, 'nulo_max': 1, 'p_emp': 3}).to_dict('records')
R['qp2_multiplos_testes'] = mt_summary

# Família primária única e pré-definida de 8 testes (4 energia >=500 UCs + 4 relâmpagos <=25 km), Holm apenas (G4)
prim8_keys = [('energia', int(EN[(EN.reg == reg) & (EN.minuc == 500) & (EN.grupo == g)].index[0])) for reg in ['A', 'B'] for g in ['C1', 'C2']] + [('raios', f'{g}_25km') for g in ['C1', 'C2', 'ambos', 'todos']]
prim8_p = [EN.loc[idx, 'p_mc'] if kind == 'energia' else rai[idx]['p_mc'] for kind, idx in prim8_keys]
prim8_h = holm_adjust(prim8_p)
R['qp2_familia_primaria_8'] = [
    dict(teste=(f"energia_{EN.loc[idx,'reg']}_500_{EN.loc[idx,'grupo']}" if kind == 'energia' else f"raios_{idx}"),
         p_mc=round(float(pr), 5), p_holm8=round(float(ph), 5), rejeita_5pct=bool(ph < 0.05))
    for (kind, idx), pr, ph in zip(prim8_keys, prim8_p, prim8_h)
]

for reg in ['A', 'B']:
    o = O[(O.reg == reg) & (O.uc >= 500)]; ds = o.fato.str.contains('descarga', case=False, na=False).values
    h = com_raio(o.ini.values, 25, -60, 5) > 0
    h50 = com_raio(o.ini.values, 50, -60, 5) > 0
    rai[f'aneel_{reg}'] = dict(n=len(o), com_raio=int(h.sum()), descarga=int(ds.sum()), descarga_com_raio=int(h[ds].sum()), outras_com_raio=int(h[~ds].sum()),
                               descarga_com_raio_50km=int(h50[ds].sum()),
                               descarga_dia_sem_raio_50km=int(sum(not (L.hora.dt.normalize() == pd.Timestamp(t).normalize()).any() for t in o.ini.values[ds])))

mA = ev_match(E[E.grupo == 'C1'], O[O.reg == 'A'], minuc=500)
rai['c1_eventos_energiaA'] = int(mA.sum()); rai['c1_eventos_energiaA_com_raio'] = int((com_raio(E[E.grupo == 'C1'].t.values[mA], 25) > 0).sum())

for g in ['C1', 'C2']:
    Eg = E[E.grupo == g]; en_m = ev_match(Eg, O[O.reg == 'A']) | ev_match(Eg, O[O.reg == 'B']); ra = com_raio(Eg.t.values, 25) > 0
    rai[f'composicao_{g}'] = dict(de=len(Eg), energia=int(en_m.sum()), so_raio=int((ra & ~en_m).sum()), nenhum=int((~ra & ~en_m).sum()),
                                  pct_volume_picos_so_raio=round(100 * Eg.n[ra & ~en_m].sum() / Eg.n.sum(), 1))
    esp = []
    for k in SH:
        tsh = Eg.t.values + np.timedelta64(k, 'D'); ok = dentro(tsh)
        esp.append(int(((com_raio(tsh[ok], 25) > 0) & ~en_m[ok]).sum()) * len(Eg) / ok.sum())
    rai[f'composicao_{g}']['so_raio_esperado'] = round(float(np.mean(esp)), 1)

rai['flashes_25km_13a18h_pct'] = round(100 * L[L.dist_km <= 25].hora.dt.hour.between(13, 18).mean(), 1)

# Dias distintos e teste com o dia como unidade (M1), sensibilidade 70/30-95/5 (A4) e sazonalidade QP2 (M7)
E_day = E.copy(); E_day['day'] = E_day.t.dt.floor('D')
E_day['glm25'] = com_raio(E_day.t.values, 25) > 0
E_day['aneel_any'] = ev_match(E_day, O[O.reg == 'A']) | ev_match(E_day, O[O.reg == 'B'])
day_stats = {}
rng_day = np.random.default_rng(42)
all_days_s = pd.date_range('2022-01-01', '2022-06-30', freq='D')
glm_days_s = set(L[L.dist_km <= 25].hora.dt.floor('D'))
for label, sub in [('todos', E_day), ('C1', E_day[E_day.grupo == 'C1']), ('C2', E_day[E_day.grupo == 'C2']), ('ambos', E_day[E_day.grupo == 'ambos'])]:
    udays = np.sort(sub.day.unique())
    obs_hd = int(sub.groupby('day')['glm25'].any().sum())
    d_lists = []
    for ud in udays:
        ts_d = sub[sub.day == ud].t.values
        vals = [int((com_raio(ts_d + np.timedelta64(k, 'D'), 25) > 0).any()) for k in SH if dentro(ts_d + np.timedelta64(k, 'D')).all()]
        d_lists.append(np.array(vals, dtype=np.int32))
    lns = np.array([len(v) for v in d_lists])
    pad = np.zeros((len(udays), int(lns.max())), dtype=np.int32)
    for i, v in enumerate(d_lists): pad[i, :len(v)] = v
    idx_d = (rng_day.random((B_MC, len(udays))) * lns).astype(int)
    sim_d = pad[np.arange(len(udays)), idx_d].sum(axis=1)
    ev_dset = set(sub.day)
    aa = sum((dd in glm_days_s) and (dd in ev_dset) for dd in all_days_s)
    bb = sum((dd in glm_days_s) and (dd not in ev_dset) for dd in all_days_s)
    cc_ = sum((dd not in glm_days_s) and (dd in ev_dset) for dd in all_days_s)
    dd_ = sum((dd not in glm_days_s) and (dd not in ev_dset) for dd in all_days_s)
    or_d, p_fd = fisher_exact([[aa, bb], [cc_, dd_]], alternative='greater')
    day_stats[label] = dict(
        eventos_com_raio=int(sub.glm25.sum()), dias_com_evento=int(len(udays)), dias_com_raio=obs_hd,
        pct_dias=round(100.0 * obs_hd / len(udays), 1), nulo_dias_pct=round(100.0 * float(sim_d.mean()) / len(udays), 1),
        p_dia_mc=round(float((1 + (sim_d >= obs_hd).sum()) / (1 + B_MC)), 5),
        fisher_diario_or=round(float(or_d), 2), fisher_diario_p=round(float(p_fd), 5),
    )
day_stats['C2_so_raio_dias'] = int(E_day[(E_day.grupo == 'C2') & E_day.glm25 & ~E_day.aneel_any].day.nunique())
day_stats['C1_so_raio_dias'] = int(E_day[(E_day.grupo == 'C1') & E_day.glm25 & ~E_day.aneel_any].day.nunique())
rai['dias_distintos_25km'] = day_stats

sens_grp = {}
for hi in [0.7, 0.8, 0.9, 0.95]:
    lo = round(1.0 - hi, 2)
    grp_s = np.where(E_day.c2 > hi, 'C2', np.where(E_day.c2 < lo, 'C1', 'ambos'))
    sens_grp[f'{int(hi*100)}_{int(round(lo*100))}'] = dict(
        C1=int((grp_s == 'C1').sum()), C2=int((grp_s == 'C2').sum()), ambos=int((grp_s == 'ambos').sum()),
        glm25_C1_pct=round(100.0 * float(E_day.loc[grp_s == 'C1', 'glm25'].mean()), 1),
        glm25_C2_pct=round(100.0 * float(E_day.loc[grp_s == 'C2', 'glm25'].mean()), 1),
    )
rai['sens_limiar_grupo'] = sens_grp

saz = {}
for nm_s, ms in [('jan_fev', [1, 2]), ('mar_jun', [3, 4, 5, 6]), ('abr_jun', [4, 5, 6])]:
    sub_s = E_day[E_day.m.isin(ms)]
    sub_c2 = sub_s[sub_s.grupo == 'C2']
    saz[nm_s] = dict(
        eventos=int(len(sub_s)), glm25=int(sub_s.glm25.sum()), glm25_pct=round(100.0 * float(sub_s.glm25.mean()), 1),
        c2_eventos=int(len(sub_c2)), c2_glm25=int(sub_c2.glm25.sum()),
        c2_glm25_pct=round(100.0 * float(sub_c2.glm25.mean()), 1),
        aneel_A_500=int(len(O[(O.reg == 'A') & (O.uc >= 500) & (O.ini.dt.month.isin(ms))])),
    )
rai['sazonalidade_qp2'] = saz

# Cobertura completa por gatilho (eventos e volume de quedas em massa) (G2)
ev_drops_s = dm_all.groupby('eid0').size()
ev_nr_s = dm_all[dm_all.causa == 'NAS-Reboot'].groupby('eid0').size()
E_day['drops'] = E_day.index.map(ev_drops_s).fillna(0).astype(int)
E_day['nas_reboot'] = E_day.index.map(ev_nr_s).fillna(0).astype(int)
E_day['cat_gatilho'] = np.where(E_day.aneel_any, 'aneel', np.where(E_day.glm25, 'so_relampago', np.where(E_day.nas_reboot >= 10, 'nas_reboot', 'sem_gatilho')))
cob_gat = {}
for grp_k in ['C1', 'C2', 'ambos', 'total']:
    sub_g = E_day if grp_k == 'total' else E_day[E_day.grupo == grp_k]
    te_g = len(sub_g); td_g = int(sub_g.drops.sum())
    cob_gat[grp_k] = {'eventos': te_g, 'quedas': td_g}
    for ck in ['aneel', 'so_relampago', 'nas_reboot', 'sem_gatilho']:
        sc_g = sub_g[sub_g.cat_gatilho == ck]
        cob_gat[grp_k][ck] = dict(
            eventos=int(len(sc_g)), pct_eventos=round(100.0 * len(sc_g) / te_g, 1),
            quedas=int(sc_g.drops.sum()), pct_quedas=round(100.0 * float(sc_g.drops.sum()) / td_g, 1),
        )
rai['cobertura_por_gatilho'] = cob_gat

# Nulo em blocos diários e excesso atribuível líquido de acaso para eventos e volume da Tabela 3 (G1)
O500_all_st = np.sort(O[O.uc >= 500].ini.values.astype('datetime64[m]').astype('datetime64[ns]'))
def _hit_aneel_all(times, w=(-10, 5)):
    t = np.asarray(times, dtype='datetime64[ns]')
    return (np.searchsorted(O500_all_st, t + np.timedelta64(w[1], 'm'), side='right') >
            np.searchsorted(O500_all_st, t + np.timedelta64(w[0], 'm'))).astype(np.int8)

rng_g1 = np.random.default_rng(42)
def _block_mc_cov(sub_df, hit_fn):
    times = sub_df.t.values.astype('datetime64[ns]')
    w_dr = sub_df.drops.values.astype(np.int64)
    tot_ev = len(times); tot_dr = int(w_dr.sum())
    obs_m = hit_fn(times)
    obs_ev = int(obs_m.sum()); obs_dr = int((obs_m * w_dr).sum())
    days = times.astype('datetime64[D]'); udays = np.unique(days)
    all_t = np.concatenate([times + np.timedelta64(int(k), 'D') for k in SH])
    all_h = hit_fn(all_t).reshape(len(SH), tot_ev)
    all_ok = dentro(all_t).reshape(len(SH), tot_ev)
    ev_l, dr_l = [], []
    for ud in udays:
        msk = (days == ud); vk = all_ok[:, msk].all(axis=1)
        ev_l.append(all_h[vk][:, msk].sum(axis=1).astype(np.int32))
        dr_l.append((all_h[vk][:, msk] * w_dr[msk]).sum(axis=1).astype(np.int64))
    lns = np.array([len(v) for v in ev_l])
    pad_ev = np.zeros((len(udays), int(lns.max())), dtype=np.int32)
    pad_dr = np.zeros((len(udays), int(lns.max())), dtype=np.int64)
    for i, (ve, vd) in enumerate(zip(ev_l, dr_l)):
        pad_ev[i, :len(ve)] = ve; pad_dr[i, :len(vd)] = vd
    idx = (rng_g1.random((B_MC, len(udays))) * lns).astype(int)
    sim_ev = pad_ev[np.arange(len(udays)), idx].sum(axis=1)
    sim_dr = pad_dr[np.arange(len(udays)), idx].sum(axis=1)
    exc_ev_p = 100.0 * (obs_ev - sim_ev) / tot_ev
    exc_dr_p = 100.0 * (obs_dr - sim_dr) / tot_dr
    # Cluster bootstrap por dia sobre (obs - nulo_dia) para IC 95% amostral (M2)
    obs_d_ev = np.array([int(obs_m[days == ud].sum()) for ud in udays], dtype=np.float64)
    obs_d_dr = np.array([float((obs_m[days == ud] * w_dr[days == ud]).sum()) for ud in udays], dtype=np.float64)
    tot_d_ev = np.array([int((days == ud).sum()) for ud in udays], dtype=np.float64)
    tot_d_dr = np.array([float(w_dr[days == ud].sum()) for ud in udays], dtype=np.float64)
    nul_d_ev = np.array([float(ve.mean()) for ve in ev_l], dtype=np.float64)
    nul_d_dr = np.array([float(vd.mean()) for vd in dr_l], dtype=np.float64)
    bi_d = rng_g1.integers(0, len(udays), size=(B_MC, len(udays)))
    b_exc_ev = 100.0 * (obs_d_ev[bi_d].sum(axis=1) - nul_d_ev[bi_d].sum(axis=1)) / np.maximum(1.0, tot_d_ev[bi_d].sum(axis=1))
    b_exc_dr = 100.0 * (obs_d_dr[bi_d].sum(axis=1) - nul_d_dr[bi_d].sum(axis=1)) / np.maximum(1.0, tot_d_dr[bi_d].sum(axis=1))
    return dict(
        obs_ev=obs_ev, obs_ev_pct=round(100.0 * obs_ev / tot_ev, 1),
        nulo_ev=round(float(sim_ev.mean()), 1), nulo_ev_pct=round(100.0 * float(sim_ev.mean()) / tot_ev, 1),
        excesso_ev_pct=round(float(exc_ev_p.mean()), 1),
        excesso_ev_ic95=[round(float(np.percentile(exc_ev_p, 2.5)), 1), round(float(np.percentile(exc_ev_p, 97.5)), 1)],
        excesso_ev_boot_ic95=[round(float(np.percentile(b_exc_ev, 2.5)), 1), round(float(np.percentile(b_exc_ev, 97.5)), 1)],
        af_ev_pct=round(100.0 * (obs_ev - float(sim_ev.mean())) / max(1, obs_ev), 1),
        obs_dr=obs_dr, obs_dr_pct=round(100.0 * obs_dr / tot_dr, 1),
        nulo_dr_pct=round(100.0 * float(sim_dr.mean()) / tot_dr, 1),
        excesso_dr_pct=round(float(exc_dr_p.mean()), 1),
        excesso_dr_ic95=[round(float(np.percentile(exc_dr_p, 2.5)), 1), round(float(np.percentile(exc_dr_p, 97.5)), 1)],
        excesso_dr_boot_ic95=[round(float(np.percentile(b_exc_dr, 2.5)), 1), round(float(np.percentile(b_exc_dr, 97.5)), 1)],
        af_dr_pct=round(100.0 * (obs_dr - float(sim_dr.mean())) / max(1, obs_dr), 1),
    )

cov_nulo = {'sobreposicao_aneel_glm25': {g: int(((E_day if g == 'total' else E_day[E_day.grupo == g]).aneel_any & (E_day if g == 'total' else E_day[E_day.grupo == g]).glm25).sum()) for g in ['C1', 'C2', 'ambos', 'total']}}
for cat_k, fn_k in [('aneel', _hit_aneel_all), ('so_relampago', lambda tt: (com_raio(tt, 25, -30, 5) & (1 - _hit_aneel_all(tt)))), ('externos_uniao', lambda tt: (_hit_aneel_all(tt) | com_raio(tt, 25, -30, 5)))]:
    cov_nulo[cat_k] = {g: _block_mc_cov(E_day if g == 'total' else E_day[E_day.grupo == g], fn_k) for g in ['C1', 'C2', 'ambos', 'total']}
# Sensibilidade de cobertura com todas as interrupções ANEEL (>=1 UC) e GLM 50 km (M1)
O1_all_st = np.sort(O[O.uc >= 1].ini.values.astype('datetime64[m]').astype('datetime64[ns]'))
def _hit_aneel_1uc(times, w=(-10, 5)):
    t = np.asarray(times, dtype='datetime64[ns]')
    return (np.searchsorted(O1_all_st, t + np.timedelta64(w[1], 'm'), side='right') >
            np.searchsorted(O1_all_st, t + np.timedelta64(w[0], 'm'))).astype(np.int8)
cov_nulo['sens_aneel_1uc'] = {g: _block_mc_cov(E_day if g == 'total' else E_day[E_day.grupo == g], _hit_aneel_1uc) for g in ['total', 'C2']}
cov_nulo['sens_aneel_1uc_glm50'] = {g: _block_mc_cov(E_day if g == 'total' else E_day[E_day.grupo == g], lambda tt: (_hit_aneel_1uc(tt) | com_raio(tt, 50, -30, 5))) for g in ['total', 'C2']}
rai['cobertura_nulo_excesso'] = cov_nulo

# Teste condicional nos dias com relâmpago (permutação entre dias de tempestade e intradiária 13h-19h) (G3)
L25_df = L[L.dist_km <= 25].copy()
L25_df['day'] = L25_df.hora.dt.floor('D')
L25_df['mod'] = L25_df.hora.dt.hour * 60 + L25_df.hora.dt.minute
storm_days = sorted(L25_df.day.unique())
fl_by_day = {dy: np.sort(gr['mod'].values) for dy, gr in L25_df.groupby('day')}
E_day['mod'] = E_day.t.dt.hour * 60 + E_day.t.dt.minute
E_day['glm25_pre'] = com_raio(E_day.t.values, 25, -30, 0) > 0

def _hm(em, fm, a=-30, b=5):
    return int(((np.searchsorted(fm, em + b) - np.searchsorted(fm, em + a)) > 0).sum())

def _hm_circ(em, fm, a=-30, b=5):
    fe = np.concatenate([fm - 1440, fm, fm + 1440])
    return int(((np.searchsorted(fe, em + b) - np.searchsorted(fe, em + a)) > 0).sum())

rng_g3 = np.random.default_rng(42)
cond_storm = {'n_dias_tempestade': len(storm_days)}
for lbl_g3, sub_g3 in [('todos', E_day), ('C1', E_day[E_day.grupo == 'C1']), ('C2', E_day[E_day.grupo == 'C2'])]:
    ss = sub_g3[sub_g3.day.isin(storm_days)]
    uds = sorted(ss.day.unique())
    ev_m = {dy: ss[ss.day == dy]['mod'].values for dy in uds}
    obs_w = int(ss.glm25.sum()); obs_p = int(ss.glm25_pre.sum()); n_ss = len(ss)
    Mw = np.array([[_hm(ev_m[ed], fl_by_day[sd], -30, 5) for sd in storm_days] for ed in uds], dtype=np.int32)
    Mp = np.array([[_hm(ev_m[ed], fl_by_day[sd], -30, 0) for sd in storm_days] for ed in uds], dtype=np.int32)
    idx_s = np.array([storm_days.index(ed) for ed in uds])
    # Permutação vetorizada entre os 75 dias de tempestade (preserva hora do dia)
    sw = np.empty(B_MC, dtype=np.int32); sp = np.empty(B_MC, dtype=np.int32)
    ar_u = np.arange(len(uds))
    for bi in range(B_MC):
        ch = rng_g3.permutation(len(storm_days))[idx_s]
        sw[bi] = Mw[ar_u, ch].sum(); sp[bi] = Mp[ar_u, ch].sum()
    # Deslocamento circular intradiário 24h (pré-calcula tabela de 1440 minutos por dia -> vetorizado)
    T24 = np.zeros((len(uds), 1440), dtype=np.int32)
    for i, ed in enumerate(uds):
        fm = fl_by_day[ed]; fe = np.concatenate([fm - 1440, fm, fm + 1440])
        em = ev_m[ed]
        sh_m = (em[:, None] + np.arange(1440)[None, :]) % 1440
        T24[i] = ((np.searchsorted(fe, sh_m + 5) - np.searchsorted(fe, sh_m - 30)) > 0).sum(axis=0)
    s24 = T24[ar_u, rng_g3.integers(0, 1440, size=(B_MC, len(uds)))].sum(axis=1)
    # Deslocamento circular intradiário restrito à janela vespertina 13h-19h (360 min)
    ss_a = ss[ss.t.dt.hour.between(13, 18)]
    uds_a = sorted(ss_a.day.unique()); obs_a = int(ss_a.glm25.sum()); n_a = len(ss_a)
    T6 = np.zeros((len(uds_a), 360), dtype=np.int32)
    for i, ed in enumerate(uds_a):
        fm = fl_by_day[ed]; em = ss_a[ss_a.day == ed]['mod'].values
        sh_m = 13 * 60 + ((em[:, None] - 13 * 60 + np.arange(360)[None, :]) % 360)
        T6[i] = ((np.searchsorted(fm, sh_m + 5) - np.searchsorted(fm, sh_m - 30)) > 0).sum(axis=0)
    s6 = T6[np.arange(len(uds_a)), rng_g3.integers(0, 360, size=(B_MC, len(uds_a)))].sum(axis=1)
    cond_storm[lbl_g3] = dict(
        eventos_dias_temp=n_ss, dias_com_evento=len(uds),
        obs_hits=obs_w, obs_pct=round(100.0 * obs_w / n_ss, 1),
        entre_dias_temp_nulo_pct=round(100.0 * float(sw.mean()) / n_ss, 1),
        entre_dias_temp_p=round(float((1 + (sw >= obs_w).sum()) / (1 + B_MC)), 5),
        entre_dias_temp_pre_obs_pct=round(100.0 * obs_p / n_ss, 1),
        entre_dias_temp_pre_nulo_pct=round(100.0 * float(sp.mean()) / n_ss, 1),
        entre_dias_temp_pre_p=round(float((1 + (sp >= obs_p).sum()) / (1 + B_MC)), 5),
        intradiario_24h_nulo_pct=round(100.0 * float(s24.mean()) / n_ss, 1),
        intradiario_24h_p=round(float((1 + (s24 >= obs_w).sum()) / (1 + B_MC)), 5),
        intradiario_13a19h_n=n_a, intradiario_13a19h_obs_pct=round(100.0 * obs_a / n_a, 1),
        intradiario_13a19h_nulo_pct=round(100.0 * float(s6.mean()) / n_a, 1),
        intradiario_13a19h_p=round(float((1 + (s6 >= obs_a).sum()) / (1 + B_MC)), 5),
    )
rai['teste_condicional_dias_tempestade'] = cond_storm

# Excesso líquido sobre o nulo condicional entre os 75 dias de tempestade (com prioridade ANEEL e bootstrap por dia) (G3/M2)
exc_sd = {}
rng_sd_b = np.random.default_rng(42)
for grp_k in ['total', 'C2']:
    sub_g = E_day if grp_k == 'total' else E_day[E_day.grupo == grp_k]
    tot_e_g = len(sub_g); tot_d_g = float(sub_g.drops.sum())
    ud_all = np.sort(sub_g.day.unique())
    aneel_m_g = sub_g.aneel_any.values.astype(bool)
    glm_m_g = sub_g.glm25.values.astype(bool)
    solo_obs_g = glm_m_g & ~aneel_m_g
    # Nulo esperado de só-relâmpago por dia: zero em dias sem tempestade; média sobre os 75 dias de tempestade nos dias com tempestade
    obs_solo_d_ev, obs_solo_d_dr, nul_solo_d_ev, nul_solo_d_dr, tot_d_ev_s, tot_d_dr_s = [], [], [], [], [], []
    storm_set_g = set(storm_days)
    for ud in ud_all:
        sm = sub_g[sub_g.day == ud]
        tot_d_ev_s.append(len(sm)); tot_d_dr_s.append(float(sm.drops.sum()))
        so_m = (sm.glm25.values & ~sm.aneel_any.values)
        obs_solo_d_ev.append(int(so_m.sum())); obs_solo_d_dr.append(float(sm.drops.values[so_m].sum()))
        if ud not in storm_set_g:
            nul_solo_d_ev.append(0.0); nul_solo_d_dr.append(0.0)
        else:
            no_an = sm[~sm.aneel_any]
            if len(no_an) == 0:
                nul_solo_d_ev.append(0.0); nul_solo_d_dr.append(0.0)
            else:
                em_v = no_an['mod'].values; dr_v = no_an.drops.values.astype(float)
                he_list, hd_list = [], []
                for sd_k in storm_days:
                    fm_k = fl_by_day[sd_k]
                    hk = (np.searchsorted(fm_k, em_v + 5) - np.searchsorted(fm_k, em_v - 30)) > 0
                    he_list.append(float(hk.sum())); hd_list.append(float(dr_v[hk].sum()))
                nul_solo_d_ev.append(float(np.mean(he_list))); nul_solo_d_dr.append(float(np.mean(hd_list)))
    obs_solo_d_ev = np.array(obs_solo_d_ev, dtype=float); obs_solo_d_dr = np.array(obs_solo_d_dr, dtype=float)
    nul_solo_d_ev = np.array(nul_solo_d_ev, dtype=float); nul_solo_d_dr = np.array(nul_solo_d_dr, dtype=float)
    tot_d_ev_s = np.array(tot_d_ev_s, dtype=float); tot_d_dr_s = np.array(tot_d_dr_s, dtype=float)
    bi_s = rng_sd_b.integers(0, len(ud_all), size=(B_MC, len(ud_all)))
    be_s = 100.0 * (obs_solo_d_ev[bi_s].sum(axis=1) - nul_solo_d_ev[bi_s].sum(axis=1)) / np.maximum(1.0, tot_d_ev_s[bi_s].sum(axis=1))
    bd_s = 100.0 * (obs_solo_d_dr[bi_s].sum(axis=1) - nul_solo_d_dr[bi_s].sum(axis=1)) / np.maximum(1.0, tot_d_dr_s[bi_s].sum(axis=1))
    exc_so_ev = round(100.0 * float((obs_solo_d_ev.sum() - nul_solo_d_ev.sum()) / tot_e_g), 1)
    exc_so_dr = round(100.0 * float((obs_solo_d_dr.sum() - nul_solo_d_dr.sum()) / tot_d_g), 1)
    an_exc_ev = cov_nulo['aneel'][grp_k]['excesso_ev_pct']
    an_exc_dr = cov_nulo['aneel'][grp_k]['excesso_dr_pct']
    exc_sd[grp_k] = dict(
        so_relamp_nulo_ev=round(float(nul_solo_d_ev.sum()), 1),
        so_relamp_nulo_ev_pct=round(100.0 * float(nul_solo_d_ev.sum() / tot_e_g), 1),
        so_relamp_nulo_dr_pct=round(100.0 * float(nul_solo_d_dr.sum() / tot_d_g), 1),
        so_relamp_excesso_ev_pct=exc_so_ev,
        so_relamp_excesso_ev_boot_ic95=[round(float(np.percentile(be_s, 2.5)), 1), round(float(np.percentile(be_s, 97.5)), 1)],
        so_relamp_excesso_dr_pct=exc_so_dr,
        so_relamp_excesso_dr_boot_ic95=[round(float(np.percentile(bd_s, 2.5)), 1), round(float(np.percentile(bd_s, 97.5)), 1)],
        externos_total_excesso_ev_pct=round(an_exc_ev + exc_so_ev, 1),
        externos_total_excesso_dr_pct=round(an_exc_dr + exc_so_dr, 1),
    )
rai['cobertura_excesso_dias_tempestade'] = exc_sd
R['raios'] = rai

# Referencia idealizada sob independencia Poisson para grade fixa de 2 min com limiar >= 10 (média e hora de pico) (6.6/6.7)
lam_2m = float((~d.mass).sum()) / (181.0 * 720.0)
p_pois10 = float(poisson.sf(THR - 1, lam_2m))
ind_hr_cnt = d.loc[~d.mass].groupby(d.loc[~d.mass, 'fim'].dt.hour).size()
ind_hr_lam = ind_hr_cnt / (181.0 * 30.0)
pk_h = int(ind_hr_lam.idxmax()); lam_pk = float(ind_hr_lam.max())
p_pois10_pk = float(poisson.sf(THR - 1, lam_pk))
R['qp1_poisson_referencia_independencia'] = dict(
    lambda_ind_2min=round(lam_2m, 4),
    p_ge10=float(f'{p_pois10:.3e}'),
    falsos_blocos_esperados_181d=float(f'{p_pois10 * 181.0 * 720.0:.3e}'),
    hora_pico=pk_h,
    lambda_ind_pico_2min=round(lam_pk, 4),
    p_ge10_pico=float(f'{p_pois10_pk:.3e}'),
    falsos_blocos_esperados_pico_181d=float(f'{p_pois10_pk * 181.0 * 30.0:.3e}'),
)

# Contraste Fisher A-C1 vs A-C2 e teste por episódio em B-C2 (M3)
ob500_st = np.sort(O[(O.reg == 'B') & (O.uc >= 500)].ini.values.astype('datetime64[m]').astype('datetime64[ns]'))
ep_b500 = []
for tt_b in ob500_st:
    if not ep_b500 or (tt_b - ep_b500[-1]) > np.timedelta64(30, 'm'):
        ep_b500.append(tt_b)
ep_b500 = np.array(ep_b500, dtype='datetime64[ns]')
# Usa o mesmo critério da Tabela 4 (>=10 assinantes distintos de C2 em [-5, +10] min)
st_bc2_ep = day_cluster_mc(ep_b500, lambda tt: distinct_subs_hit('C2', tt))
R['qp2_energia_contraste_e_episodios'] = dict(
    A_C2_clopper_pearson_ic95_sup_pct=round(float(100.0 * (1.0 - 0.025 ** (1.0 / 17.0))), 1),
    B_500_episodios_total=int(len(ep_b500)),
    B_C2_episodios_hit=int(st_bc2_ep['obs_h']),
    B_C2_episodios_pct=st_bc2_ep['pct'],
    B_C2_episodios_nulo_mc_pct=st_bc2_ep['nulo_mc'],
    B_C2_episodios_p_mc=st_bc2_ep['p_mc'],
)
# Família primária de 8 testes substituindo B-C2 por p_mc por episódio (N2)
prim8_p_ep = [st_bc2_ep['p_mc'] if (kind == 'energia' and EN.loc[idx, 'reg'] == 'B' and EN.loc[idx, 'grupo'] == 'C2') else pr
              for (kind, idx), pr in zip(prim8_keys, prim8_p)]
prim8_h_ep = holm_adjust(prim8_p_ep)
R['qp2_familia_primaria_8_episodio'] = [
    dict(teste=(f"energia_{EN.loc[idx,'reg']}_500_{EN.loc[idx,'grupo']}" if kind == 'energia' else f"raios_{idx}"),
         p_mc=round(float(pr), 5), p_holm8=round(float(ph), 5), rejeita_5pct=bool(ph < 0.05))
    for (kind, idx), pr, ph in zip(prim8_keys, prim8_p_ep, prim8_h_ep)
]

# Fração de sessões ATIVAS derrubadas, sobreviventes persistentes e dispersão intra-evento em C2 grande vs C1 grande (G1/G2)
ev_bounds_df = d[d.mass].groupby(d.loc[d.mass, 'bin'].map(bin_to_eid))['bin'].agg(['min', 'max'])
S_c2_act = S[S.grupo == 'C2'][['assinante', 'inicio', 'fim']].copy()
S_c1_act = S[S.grupo == 'C1'][['assinante', 'inicio', 'fim']].copy()
c2_act_rows = []
surv_freq = {}
p10_lc, p50_lc, p90_lc, iqr_lc = [], [], [], []
nas_reboot_eid = None
for eid_i, row_e in E_day[(E_day.grupo == 'C2') & (E_day.n >= 300)].iterrows():
    t0_e = ev_bounds_df.loc[eid_i, 'min']; t1_e = ev_bounds_df.loc[eid_i, 'max'] + pd.Timedelta(minutes=2)
    act_s = set(S_c2_act.loc[(S_c2_act.inicio <= t0_e) & (S_c2_act.fim >= t0_e), 'assinante'])
    sub_dm = dm_all[(dm_all.eid0 == eid_i) & (dm_all.grupo == 'C2')]
    drp_s = set(sub_dm.assinante)
    surv_s = set(S_c2_act.loc[(S_c2_act.inicio <= t0_e) & (S_c2_act.fim >= t1_e), 'assinante'])
    vc_f = sub_dm.fim.value_counts()
    is_nr = bool(row_e.nas_reboot >= 10)
    if is_nr:
        nas_reboot_eid = eid_i
    else:
        for u_s in surv_s:
            surv_freq[u_s] = surv_freq.get(u_s, 0) + 1
        rel_s = sub_dm.religamento_s.dropna()
        rel_s = rel_s[rel_s >= 0]
        if len(rel_s):
            p10_lc.append(float(np.percentile(rel_s, 10)))
            p50_lc.append(float(np.percentile(rel_s, 50)))
            p90_lc.append(float(np.percentile(rel_s, 90)))
            iqr_lc.append(float(np.percentile(rel_s, 75) - np.percentile(rel_s, 25)))
    c2_act_rows.append(dict(
        eid=int(eid_i), n=int(row_e.n), ativas=len(act_s), sobreviventes=len(surv_s),
        frac_ativas=len(act_s & drp_s) / max(1, len(act_s)),
        top1_min=float(vc_f.iloc[0] / len(sub_dm)),
        top2_min=float(vc_f.iloc[:2].sum() / len(sub_dm)),
        is_nas_reboot=is_nr,
    ))
df_c2a = pd.DataFrame(c2_act_rows)
df_c2a_lc = df_c2a[~df_c2a.is_nas_reboot]
n_lc_c2 = int(len(df_c2a_lc))
surv_ge50 = {u for u, c in surv_freq.items() if c >= 0.5 * n_lc_c2}
surv_ge80 = {u for u, c in surv_freq.items() if c >= 0.8 * n_lc_c2}
# Comportamento dos sobreviventes persistentes (>=50%) no NAS-Reboot e nos eventos ANEEL B>=500
def _check_pers_in_eid(eid_k):
    t0_k = ev_bounds_df.loc[eid_k, 'min']; t1_k = ev_bounds_df.loc[eid_k, 'max'] + pd.Timedelta(minutes=2)
    act_k = set(S_c2_act.loc[(S_c2_act.inicio <= t0_k) & (S_c2_act.fim >= t0_k), 'assinante'])
    drp_k = set(dm_all.loc[(dm_all.eid0 == eid_k) & (dm_all.grupo == 'C2'), 'assinante'])
    p_act = surv_ge50 & act_k
    return dict(ativos=len(p_act), cairam=len(p_act & drp_k))
pers_nr = _check_pers_in_eid(nas_reboot_eid) if nas_reboot_eid is not None else {}
b500_eids = E_day.index[E_day.grupo.isin(['C2', 'ambos']) & ev_match(E_day, O[O.reg == 'B'], minuc=500)]
pers_b500 = {str(E_day.loc[ek, 't']): dict(grupo=str(E_day.loc[ek, 'grupo']), **_check_pers_in_eid(ek)) for ek in b500_eids}
# Assinatura detalhada do único episódio exclusivo de C2 com ANEEL em B (03/03/2022)
ep0303_info = {}
for ek in b500_eids:
    if str(E_day.loc[ek, 'grupo']) == 'C2':
        t0_k = ev_bounds_df.loc[ek, 'min']
        act_k = set(S_c2_act.loc[(S_c2_act.inicio <= t0_k) & (S_c2_act.fim >= t0_k), 'assinante'])
        sub_k = dm_all[(dm_all.eid0 == ek) & (dm_all.grupo == 'C2')]
        rel_k = sub_k.religamento_s.dropna(); rel_k = rel_k[rel_k >= 0]
        ep0303_info = dict(
            inicio=str(E_day.loc[ek, 't']), ativas=len(act_k), derrubadas=len(act_k & set(sub_k.assinante)),
            rec_med_s=round(float(np.median(rel_k)), 1), rec_p10_s=round(float(np.percentile(rel_k, 10)), 1),
            rec_p90_s=round(float(np.percentile(rel_k, 90)), 1), **_check_pers_in_eid(ek),
        )
c1_act_fracs = []
for eid_i, row_e in E_day[(E_day.grupo == 'C1') & (E_day.n >= 300)].iterrows():
    t0_e = ev_bounds_df.loc[eid_i, 'min']
    act_s = set(S_c1_act.loc[(S_c1_act.inicio <= t0_e) & (S_c1_act.fim >= t0_e), 'assinante'])
    drp_s = set(dm_all.loc[(dm_all.eid0 == eid_i) & (dm_all.grupo == 'C1'), 'assinante'])
    c1_act_fracs.append(len(act_s & drp_s) / max(1, len(act_s)))
R['c2_sessoes_ativas_e_dispersao'] = dict(
    C2_n300_total=int(len(df_c2a)),
    C2_n300_ativas_med=round(float(df_c2a.ativas.median()), 1),
    C2_n300_frac_ativas_med_pct=round(100.0 * float(df_c2a.frac_ativas.median()), 1),
    C2_n300_frac_ativas_iqr_pct=[round(100.0 * float(df_c2a.frac_ativas.quantile(0.25)), 1), round(100.0 * float(df_c2a.frac_ativas.quantile(0.75)), 1)],
    C2_n300_frac_ativas_min_pct=round(100.0 * float(df_c2a.frac_ativas.min()), 1),
    C2_n300_ge95_count=int((df_c2a.frac_ativas >= 0.95).sum()),
    C2_n300_lc_sobreviventes_med=round(float(df_c2a_lc.sobreviventes.median()), 1),
    C2_n300_lc_sobreviventes_distintos=int(len(surv_freq)),
    C2_n300_lc_sobreviventes_ge50_pct=int(len(surv_ge50)),
    C2_n300_lc_sobreviventes_ge80_pct=int(len(surv_ge80)),
    C2_n300_lc_pers_no_nas_reboot=pers_nr,
    C2_n300_lc_pers_em_B500=pers_b500,
    C2_episodio_B_exclusivo_0303=ep0303_info,
    C2_n300_lc_rec_intra_p10_s=round(float(np.median(p10_lc)), 1),
    C2_n300_lc_rec_intra_p50_s=round(float(np.median(p50_lc)), 1),
    C2_n300_lc_rec_intra_p90_s=round(float(np.median(p90_lc)), 1),
    C2_n300_lc_rec_intra_iqr_s=round(float(np.median(iqr_lc)), 1),
    C2_n300_top1_min_med_pct=round(100.0 * float(df_c2a.top1_min.median()), 1),
    C2_n300_top2_min_med_pct=round(100.0 * float(df_c2a.top2_min.median()), 1),
    C2_nas_reboot_ativas=int(df_c2a[df_c2a.is_nas_reboot].ativas.iloc[0]),
    C2_nas_reboot_sobreviventes=int(df_c2a[df_c2a.is_nas_reboot].sobreviventes.iloc[0]),
    C1_n300_count=int(len(c1_act_fracs)),
    C1_n300_frac_ativas_med_pct=round(100.0 * float(np.median(c1_act_fracs)), 1),
    C1_n300_frac_ativas_iqr_pct=[round(100.0 * float(np.quantile(c1_act_fracs, 0.25)), 1), round(100.0 * float(np.quantile(c1_act_fracs, 0.75)), 1)],
)

# Tempo de reconexão por origem do evento em massa (com IQR) (M2)
d_mass = d[d.mass & d.religamento_s.notna() & (d.religamento_s >= 0)].copy()
d_mass['eid0'] = d_mass['bin'].map(bin_to_eid)
ev_med_rel = d_mass.groupby('eid0').religamento_s.median()
ev_pct3_rel = d_mass.groupby('eid0').religamento_s.apply(lambda s: 100 * (s <= 180).mean())
rel_ev = {}
for g in ['C1', 'C2']:
    Eg = E[E.grupo == g].copy()
    en_m = ev_match(Eg, O[O.reg == 'A']) | ev_match(Eg, O[O.reg == 'B'])
    ra_m = com_raio(Eg.t.values, 25) > 0
    for cname, mask in [('energia', en_m), ('so_raio', ra_m & ~en_m), ('nenhum', ~ra_m & ~en_m)]:
        idx_e = Eg.index[mask]
        meds = ev_med_rel.reindex(idx_e).dropna()
        sub_d = d_mass[d_mass.eid0.isin(idx_e)].religamento_s
        if len(meds):
            rel_ev[f'{g}_{cname}'] = dict(
                eventos=int(len(meds)),
                mediana_das_medianas_min=round(float(meds.median() / 60.0), 2),
                iqr_min=[round(float(meds.quantile(0.25) / 60.0), 2), round(float(meds.quantile(0.75) / 60.0), 2)],
                quedas_ate_3min_pct=round(float(100 * (sub_d <= 180).mean()), 1),
                eventos_mediana_ate_3min_pct=round(float(100 * (meds <= 180).mean()), 1),
                eventos_mediana_ate_5min_pct=round(float(100 * (meds <= 300).mean()), 1),
            )
R['religamento_eventos'] = rel_ev

# Estratificação da reconexão por tamanho do evento e regressão em C2 (A3)
E_rec = E_day.copy()
E_rec['med_rec_min'] = E_rec.index.map(ev_med_rel / 60.0)
c2_rs = E_rec[(E_rec.grupo == 'C2') & (E_rec.cat_gatilho.isin(['so_relampago', 'sem_gatilho']))].dropna(subset=['med_rec_min'])
c2_sr_all = c2_rs[c2_rs.cat_gatilho == 'so_relampago']
c2_sr_300 = c2_sr_all[c2_sr_all.n >= 300]
c2_sg_300 = c2_rs[(c2_rs.cat_gatilho == 'sem_gatilho') & (c2_rs.n >= 300)]
c2_sg_curto = c2_rs[(c2_rs.cat_gatilho == 'sem_gatilho') & (c2_rs.med_rec_min <= 3.0)]
c2_sg_longo = c2_rs[(c2_rs.cat_gatilho == 'sem_gatilho') & (c2_rs.med_rec_min > 3.0)]
c1_big300 = E_rec[(E_rec.grupo == 'C1') & (E_rec.n >= 300) & (E_rec.cat_gatilho.isin(['so_relampago', 'sem_gatilho']))].dropna(subset=['med_rec_min'])
_, p_mw_300 = mannwhitneyu(c2_sr_300.med_rec_min, c2_sg_300.med_rec_min, alternative='two-sided')
_, p_mw_curto = mannwhitneyu(c2_sr_all.med_rec_min, c2_sg_curto.med_rec_min, alternative='two-sided')
rho_sr, p_rho_sr = spearmanr(c2_sr_all.n, c2_sr_all.med_rec_min)
c2_le3 = c2_rs[c2_rs.med_rec_min <= 3.0]
X_ols = np.column_stack([np.ones(len(c2_le3)), np.log(c2_le3.n.values), (c2_le3.cat_gatilho == 'so_relampago').astype(float).values])
y_ols = c2_le3.med_rec_min.values
beta_ols, *_ = np.linalg.lstsq(X_ols, y_ols, rcond=None)
res_ols = y_ols - X_ols @ beta_ols
se_ols = np.sqrt(np.diag(((res_ols @ res_ols) / (len(y_ols) - 3)) * np.linalg.inv(X_ols.T @ X_ols)))
t_ols = beta_ols / se_ols
R['religamento_por_tamanho'] = dict(
    C2_n300_so_relampago=dict(n=int(len(c2_sr_300)), med_min=round(float(c2_sr_300.med_rec_min.median()), 2),
                              iqr_min=[round(float(c2_sr_300.med_rec_min.quantile(0.25)), 2), round(float(c2_sr_300.med_rec_min.quantile(0.75)), 2)]),
    C2_n300_sem_gatilho=dict(n=int(len(c2_sg_300)), med_min=round(float(c2_sg_300.med_rec_min.median()), 2),
                             iqr_min=[round(float(c2_sg_300.med_rec_min.quantile(0.25)), 2), round(float(c2_sg_300.med_rec_min.quantile(0.75)), 2)]),
    C2_n300_mannwhitney_p=round(float(p_mw_300), 4),
    C2_sem_gatilho_curto_le3m=dict(n=int(len(c2_sg_curto)), tam_med=round(float(c2_sg_curto.n.median()), 1),
                                   med_min=round(float(c2_sg_curto.med_rec_min.median()), 2),
                                   iqr_min=[round(float(c2_sg_curto.med_rec_min.quantile(0.25)), 2), round(float(c2_sg_curto.med_rec_min.quantile(0.75)), 2)],
                                   mannwhitney_vs_relamp_p=round(float(p_mw_curto), 4)),
    C2_sem_gatilho_longo_gt3m=dict(n=int(len(c2_sg_longo)), tam_med=round(float(c2_sg_longo.n.median()), 1),
                                   tam_iqr=[round(float(c2_sg_longo.n.quantile(0.25)), 1), round(float(c2_sg_longo.n.quantile(0.75)), 1)],
                                   med_min=round(float(c2_sg_longo.med_rec_min.median()), 2),
                                   iqr_min=[round(float(c2_sg_longo.med_rec_min.quantile(0.25)), 2), round(float(c2_sg_longo.med_rec_min.quantile(0.75)), 2)]),
    C2_so_relampago_spearman_tam_rec=dict(rho=round(float(rho_sr), 3), p=round(float(p_rho_sr), 4)),
    C2_le3m_ols=dict(n=int(len(y_ols)), coef_log_n=round(float(beta_ols[1]), 3), t_log_n=round(float(t_ols[1]), 2),
                     coef_relampago=round(float(beta_ols[2]), 3), t_relampago=round(float(t_ols[2]), 2)),
    C1_n300_nao_aneel=dict(n=int(len(c1_big300)), med_min=round(float(c1_big300.med_rec_min.median()), 2),
                           pct_le3m=round(100.0 * float((c1_big300.med_rec_min <= 3.0).mean()), 1)),
)

# Equivalência formal (Hodges-Lehmann + IC 95% + TOST) e regressões sem truncamento em Y (I1, I2, M3)
x_sr_300 = c2_sr_300.med_rec_min.values; x_sg_300 = c2_sg_300.med_rec_min.values
hl_diff = float(np.median((x_sr_300[:, None] - x_sg_300[None, :]).ravel()))
rng_eq = np.random.default_rng(42)
hl_boot = [float(np.median((rng_eq.choice(x_sr_300, len(x_sr_300), replace=True)[:, None] -
                            rng_eq.choice(x_sg_300, len(x_sg_300), replace=True)[None, :]).ravel())) for _ in range(10000)]
tost_res = {}
for dm_t in [0.15, 0.20, 0.25]:
    _, p_gt = mannwhitneyu(x_sr_300 + dm_t, x_sg_300, alternative='greater')
    _, p_lt = mannwhitneyu(x_sr_300 - dm_t, x_sg_300, alternative='less')
    tost_res[f'margem_{int(round(dm_t*60))}s'] = round(float(max(p_gt, p_lt)), 5)

# Sensibilidade TOST com controle limpo (sem relâmpago <=50 km e fora de dias de tempestade 25 km) (M2)
sg_glm50 = com_raio(c2_sg_300.t.values, 50, -30, 5) > 0
sg_storm = c2_sg_300.day.isin(storm_days).values
c2_sg_limpo = c2_sg_300[~sg_glm50 & ~sg_storm]
x_sg_limpo = c2_sg_limpo.med_rec_min.values
hl_limpo = float(np.median((x_sr_300[:, None] - x_sg_limpo[None, :]).ravel()))
hl_limpo_boot = [float(np.median((rng_eq.choice(x_sr_300, len(x_sr_300), replace=True)[:, None] -
                                    rng_eq.choice(x_sg_limpo, len(x_sg_limpo), replace=True)[None, :]).ravel())) for _ in range(10000)]
_, p_gt_l = mannwhitneyu(x_sr_300 + 0.25, x_sg_limpo, alternative='greater')
_, p_lt_l = mannwhitneyu(x_sr_300 - 0.25, x_sg_limpo, alternative='less')
tost_limpo = dict(
    n_sem_coinc_total=int(len(c2_sg_300)),
    n_com_glm50=int(sg_glm50.sum()),
    n_em_dia_tempestade=int(sg_storm.sum()),
    n_limpo=int(len(c2_sg_limpo)),
    med_limpo_min=round(float(np.median(x_sg_limpo)), 2),
    hl_s=round(hl_limpo * 60.0, 1),
    hl_ic95_s=[round(float(np.percentile(hl_limpo_boot, 2.5) * 60.0), 1), round(float(np.percentile(hl_limpo_boot, 97.5) * 60.0), 1)],
    tost_15s_p=round(float(max(p_gt_l, p_lt_l)), 5),
)

def _ols_hc3_dict(y_v, X_v, nms):
    n_o, k_o = X_v.shape
    b_o, *_ = np.linalg.lstsq(X_v, y_v, rcond=None)
    e_o = y_v - X_v @ b_o
    xtx_i = np.linalg.inv(X_v.T @ X_v)
    h_o = np.sum((X_v @ xtx_i) * X_v, axis=1)
    V_o = xtx_i @ (X_v.T @ np.diag((e_o / (1.0 - h_o)) ** 2) @ X_v) @ xtx_i
    se_o = np.sqrt(np.diag(V_o)); tv_o = b_o / se_o
    pv_o = 2.0 * (1.0 - tdist.cdf(np.abs(tv_o), df=n_o - k_o))
    tc_o = float(tdist.ppf(0.975, df=n_o - k_o))
    return {nm: dict(beta=round(float(b), 3), ic95=[round(float(b - tc_o * s), 3), round(float(b + tc_o * s), 3)],
                     p=round(float(p), 4)) for nm, b, s, p in zip(nms, b_o, se_o, pv_o)}

X_85 = np.column_stack([np.ones(len(c2_rs)), np.log(c2_rs.n.values), (c2_rs.cat_gatilho == 'so_relampago').astype(float).values])
y_85 = np.log(c2_rs.med_rec_min.values)
b0_85 = np.linalg.lstsq(X_85, y_85, rcond=None)[0]
bh_lad = minimize(lambda b: np.sum(np.abs(y_85 - X_85 @ b)), b0_85, method='Nelder-Mead', options={'maxiter': 10000}).x
rng_lad = np.random.default_rng(42)
lad_bs = np.array([minimize(lambda b: np.sum(np.abs(y_85[ii] - X_85[ii] @ b)), bh_lad, method='Nelder-Mead', options={'maxiter': 5000}).x
                   for ii in [rng_lad.integers(0, len(y_85), size=len(y_85)) for _ in range(1000)]])
c2_n300_all = c2_rs[c2_rs.n >= 300]
X_300 = np.column_stack([np.ones(len(c2_n300_all)), np.log(c2_n300_all.n.values), (c2_n300_all.cat_gatilho == 'so_relampago').astype(float).values])
R['religamento_equivalencia_e_regressao'] = dict(
    C2_n300_hodges_lehmann_min=round(hl_diff, 3),
    C2_n300_hodges_lehmann_s=round(hl_diff * 60.0, 1),
    C2_n300_hl_ic95_min=[round(float(np.percentile(hl_boot, 2.5)), 3), round(float(np.percentile(hl_boot, 97.5)), 3)],
    C2_n300_hl_ic95_s=[round(float(np.percentile(hl_boot, 2.5) * 60.0), 1), round(float(np.percentile(hl_boot, 97.5) * 60.0), 1)],
    C2_n300_tost=tost_res,
    C2_n300_tost_controle_limpo=tost_limpo,
    C2_todos85_log_ols_hc3=_ols_hc3_dict(y_85, X_85, ['intercepto', 'log_n', 'relampago']),
    C2_todos85_log_lad={nm: dict(beta=round(float(bh_lad[j]), 3),
                                 ic95=[round(float(np.percentile(lad_bs[:, j], 2.5)), 3), round(float(np.percentile(lad_bs[:, j], 97.5)), 3)])
                        for j, nm in enumerate(['intercepto', 'log_n', 'relampago'])},
    C2_n300_exogeno_ols_hc3=_ols_hc3_dict(c2_n300_all.med_rec_min.values, X_300, ['intercepto', 'log_n', 'relampago']),
    C2_sem_gatilho_curto_composicao=dict(total=int(len(c2_sg_curto)), n_ge300=int((c2_sg_curto.n >= 300).sum()),
                                         n_100_299=int(((c2_sg_curto.n >= 100) & (c2_sg_curto.n < 300)).sum()),
                                         n_lt100=int((c2_sg_curto.n < 100).sum())),
)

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

NM4 = {'persistencia': 'Dias com queda', 'logreg': 'Reg. Logística', 'contagem': 'Contagem de quedas',
       'iforest_5vars': 'IForest (5 atrib.)', 'regras': 'Regras', 'iforest': 'IForest (6 atrib.)', 'aleatorio': 'Aleatório'}
NM = {'persistencia': 'Dias com queda', 'contagem': 'Contagem de quedas', 'regras': 'Regras', 'iforest': 'Isolation Forest', 'aleatorio': 'Aleatório'}
with open(os.path.join(OUT, 'tab_qp3.tex'), 'w', encoding='utf-8') as f:
    f.write('\\begin{tabular}{lrrrrr}\n\\hline\nDetector (4 pares fev--jun) & Precisão & Lift (IC 95\\%) & Cobertura & Prec. (novos) & Lift novos (IC 95\\%) \\\\\n\\hline\n')
    for det in METH4:
        r4 = q3_4p[det]
        f.write(f'{NM4[det]} & {f2(r4["prec"])} & {f2(r4["lift"])} ({f2(r4["lift_ic95"][0])}--{f2(r4["lift_ic95"][1])}) & {f1(100*r4["recall"])}\\% & {f2(r4["nov_prec"])} & {f2(r4["nov_lift"])} ({f2(r4["nov_lift_ic95"][0])}--{f2(r4["nov_lift_ic95"][1])}) \\\\\n')
    f.write('\\hline\n\\end{tabular}\n')

with open(os.path.join(OUT, 'tab_energia.tex'), 'w', encoding='utf-8') as f:
    f.write('\\begin{tabular}{llrrr}\n\\hline\nMunicípio & Grupo & Interrupções & Com $\\geq$10 assin. & Nulo (média / máx.) \\\\\n\\hline\n')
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
draw_box(6.82, 1.34, 1.78, 0.92, 'QP2: energia\ne relâmpagos', fc='#e6f2fa', ec=C_BLUE)
draw_box(6.82, 0.16, 1.78, 0.92, 'QP3: persistência\nsob orçamento K', fc='#e6f2fa', ec=C_BLUE)
draw_box(9.00, 1.34, 1.30, 0.92, 'ANEEL,\nGOES-16\nGLM', fc='#fdf0e6', ec=C_ORANGE, ls='--')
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

# Figura 1(b): perfil horário normalizado por categoria (fontes ampliadas — B2)
fig, ax = plt.subplots(figsize=(3.4, 2.42))
hrs = np.arange(24)
h_mass = d[d.mass].fim.dt.hour.value_counts(normalize=True).reindex(hrs, fill_value=0).values * 100
h_ind = d[~d.mass].fim.dt.hour.value_counts(normalize=True).reindex(hrs, fill_value=0).values * 100
ax.bar(hrs - 0.21, h_mass, width=0.42, color=C_BLUE, label='Em massa', edgecolor='white', lw=0.3)
ax.bar(hrs + 0.21, h_ind, width=0.42, color=C_ORANGE, label='Individuais', hatch='///', edgecolor='white', lw=0.3)
ax.axhline(100 / 24, color=C_GRAY, lw=0.9, ls=':', label='Uniforme (4,2%)')
pt_comma1 = FuncFormatter(lambda x, _: f'{x:.0f}')
ax.yaxis.set_major_formatter(pt_comma1)
ax.set_xlabel('Hora do dia', fontsize=10.5); ax.set_ylabel('% na categoria', fontsize=10.5)
ax.set_xticks(range(0, 24, 3)); ax.set_xlim(-0.8, 23.8); ax.tick_params(labelsize=9.5)
ax.legend(frameon=True, facecolor='white', framealpha=0.90, edgecolor='none', fontsize=8.4, loc='upper left')
fig.tight_layout(pad=0.35); fig.savefig(os.path.join(OUT, 'fig_horario.pdf')); plt.close(fig)

# Figura 1(a): ECDF do tamanho dos eventos por grupo (fontes ampliadas — B2)
fig, ax = plt.subplots(figsize=(3.4, 2.42))
for g, col, ls in [('C1', C_BLUE, '-'), ('C2', C_ORANGE, '--'), ('ambos', C_TEAL, '-.')]:
    v = np.sort(E[E.grupo == g].n.values)
    ax.step(v, np.arange(1, len(v) + 1) / len(v), where='post', color=col, linestyle=ls, lw=1.8, label=f'{g} (n={len(v)})')
ax.set_xscale('log'); ax.yaxis.set_major_formatter(pt_comma2)
ax.set_xlabel('Assinantes por evento', fontsize=10.5); ax.set_ylabel('Fração acumulada', fontsize=10.5)
ax.tick_params(labelsize=9.5)
ax.legend(frameon=True, facecolor='white', framealpha=0.90, edgecolor='none', loc='lower right', fontsize=8.6)
fig.tight_layout(pad=0.35); fig.savefig(os.path.join(OUT, 'fig_eventos.pdf')); plt.close(fig)

# Figura 3: quedas por minuto em torno das interrupções de A (n=17) e B (n=62) lado a lado (B2)
oB500_all = O[(O.reg == 'B') & (O.uc >= 500)]
fig, axes = plt.subplots(1, 2, figsize=(6.35, 2.45), sharex=True)
lags = np.arange(-30, 61)
for ax, (tit, odf) in zip(axes, [('(a) Município A (n=17, conj. exclusivo)', oA), ('(b) Município B (n=62, conj. regionais)', oB500_all)]):
    ax.axvspan(-5, 10, color='#bbbbbb', alpha=0.38, label='Janela [−5, +10)')
    for g, col, ls in [('C1', C_BLUE, '-'), ('C2', C_ORANGE, '--')]:
        y = [np.mean(cnt(ts[g], odf.ini.values, int(l), int(l) + 1)) for l in lags]
        ax.plot(lags, y, color=col, linestyle=ls, lw=1.8, label=g)
    ax.axvline(0, color='#333333', lw=0.9, ls=':')
    ax.set_title(tit, fontsize=8.8, pad=4)
    ax.set_xlabel('Minutos desde o início da interrupção')
axes[0].set_ylabel('Quedas/min (média)')
axes[0].legend(frameon=True, facecolor='white', framealpha=0.9, edgecolor='none', fontsize=7.6, loc='upper right')
axes[1].legend(frameon=True, facecolor='white', framealpha=0.9, edgecolor='none', fontsize=7.6, loc='upper right')
fig.tight_layout(pad=0.35); fig.savefig(os.path.join(OUT, 'fig_energia.pdf')); plt.close(fig)

# Figura suplementar: lift vs orçamento K
fig, ax = plt.subplots(figsize=(W1, 2.6)); q = Q3[Q3.alvo == 'dias10']
for det, col, ls, mk in [('persistencia', C_PURPLE, '-', 'o'), ('contagem', C_BLUE, '--', 's'), ('regras', C_ORANGE, '-.', '^'), ('iforest', C_TEAL, ':', 'd'), ('aleatorio', C_GRAY, '-', 'x')]:
    z = q[q.det == det]; ax.plot(z.K, z.lift, color=col, linestyle=ls, marker=mk, ms=3.5, label=NM[det])
ax.set_xlabel('Orçamento K (alertas/mês)'); ax.set_ylabel('Lift em t+1'); ax.set_xticks(KS); ax.set_ylim(0, None)
ax.legend(frameon=False, fontsize=7, ncol=2, loc='upper center', bbox_to_anchor=(0.5, -0.32))
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_lift.pdf')); plt.close(fig)

# Reanalises exploratorias focais, com protocolo documentado antes de inspecionar resultados.
exec(compile(open(os.path.join(ROOT, 'codigo', 'revisoes_v311.py'), encoding='utf-8').read(),
             'revisoes_v311.py', 'exec'), globals())

exec(compile(open(os.path.join(ROOT, 'codigo', 'revisoes_v312.py'), encoding='utf-8').read(), 'revisoes_v312.py', 'exec'), globals())

# Sensibilidade descritiva pos-analise da amplitude e volume (v3.13).
from revisoes_v313 import analisar_volume
R['qp1_sensibilidade_amplitude_v313'] = analisar_volume(ROOT)

def conv(o):
    if isinstance(o, dict): return {str(k): conv(v) for k, v in o.items()}
    if isinstance(o, list): return [conv(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return o
json.dump(conv(R), open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('ok', R['sessoes'], R['pct_massa'], R['eventos'])
