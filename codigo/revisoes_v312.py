"""Reanalises exploratorias v3.12, executadas no namespace do pipeline.
Regras e limites: PROTOCOLO_V312.md, definido antes desta execucao.
"""
from pathlib import Path
import hashlib
import time

_started312 = time.perf_counter()
_targets312 = ['dias10', 'novos']
_methods312 = ['persistencia', 'contagem', 'logreg', 'iforest_5vars']
_b312, _seed312, _family312 = 50000, 312, 8
_rng312 = np.random.default_rng(_seed312)
_draws312 = np.empty((_b312, _family312), dtype=np.float64)

# Todas as celulas usam os mesmos pesos de assinante; quatro meses juntos.
_mat312 = []
for _target, _positive, _eligible in [('dias10', inTd4, inU4), ('novos', inTn4, inUn4)]:
    _mat312.extend([_positive, _eligible])
    for _method in _methods312:
        for _mode in ['individual', 'todas']:
            _mask = rank_masks[_mode][_target][_method]
            _mat312.extend([_mask & _positive, _mask])
_mat312 = np.concatenate(_mat312, axis=0).T.astype(np.float64)
for _start312 in range(0, _b312, 128):
    _stop312 = min(_start312 + 128, _b312)
    _indices = _rng312.integers(0, ns4, size=(_stop312-_start312, ns4))
    _weights = np.array([np.bincount(_row, minlength=ns4) for _row in _indices], dtype=np.float64)
    _vals = (_weights @ _mat312).reshape(len(_weights), 2, 18, 4)
    for _ti in range(2):
        _npos, _nelig = _vals[:, _ti, 0], _vals[:, _ti, 1]
        if np.any(_npos == 0) or np.any(_nelig == 0):
            raise ValueError('Replica sem positivos/elegiveis: nao substituir silenciosamente.')
        _prev = _npos / _nelig
        for _mi in range(4):
            _base = 2 + 4*_mi
            _hit_i, _n_i, _hit_a, _n_a = [_vals[:, _ti, _base+j] for j in range(4)]
            if np.any(_n_i == 0) or np.any(_n_a == 0):
                raise ValueError('Replica sem alertas: procedimento precisa de revisao.')
            _draws312[_start312:_stop312, _ti*4+_mi] = ((_hit_i/_n_i - _hit_a/_n_a)/_prev).mean(axis=1)

_rows312 = []
for _ti, _target in enumerate(_targets312):
    for _mi, _method in enumerate(_methods312):
        _z = abdf[(abdf.alvo == _target) & (abdf.detector == _method)]
        _ind = float(_z[_z.modo == 'individual'].lift.mean())
        _all = float(_z[_z.modo == 'todas'].lift.mean())
        _point = _ind-_all
        _q95 = np.quantile(_draws312[:, _ti*4+_mi], [.025, .975])
        _qfam = np.quantile(_draws312[:, _ti*4+_mi], [.05/(2*_family312), 1-.05/(2*_family312)])
        _lo95, _hi95 = 2*_point-_q95[::-1]
        _lofam, _hifam = 2*_point-_qfam[::-1]
        _rows312.append(dict(alvo=_target, detector=_method, lift_todas=_all,
            lift_individual=_ind, delta_lift=_point, ic95_basic_inf=float(_lo95),
            ic95_basic_sup=float(_hi95), ic_familiar95_basic_bonf_inf=float(_lofam),
            ic_familiar95_basic_bonf_sup=float(_hifam),
            sinal_positivo_ajustado=bool(_lofam > 0), B=_b312, semente=_seed312))
pd.DataFrame(_rows312).to_csv(os.path.join(OUT, 'ablacao_inferencia_familiar_v312.csv'), index=False, lineterminator='\n')
pd.DataFrame(_draws312, columns=[t+'__'+m for t in _targets312 for m in _methods312]).to_csv(
    os.path.join(OUT, 'ablacao_bootstrap_lift_v312.csv.gz'), index=False, compression={'method':'gzip','mtime':0}, lineterminator='\n')
R['qp3_ablacao_inferencia_v312'] = dict(
    familia='8 diferencas de lift: 4 metodos x 2 alvos individuais; nao e a familia QP2.',
    metodo='Bootstrap basico pareado por assinante, mesmos pesos nos quatro meses e oito contrastes; Bonferroni alpha/8.',
    B=_b312, semente=_seed312, nivel_individual_bonferroni=1-.05/_family312,
    cobertura_familiar_nominal=.95, condicionado_a_rankings=True,
    limites='Cobertura aproximada depende do bootstrap e da intercambialidade entre assinantes; nao incorpora reajuste, novos meses ou provedores.',
    contrastes=_rows312)
print('v3.12: familia de oito contrastes calculada, B=50000', flush=True)

# Razao mensal lift/teto: descritiva; nunca dividir medias com denominadores distintos.
_ratio312 = abdf.merge(pd.DataFrame(ceil_rows), on=['t','alvo','N','P','K'], suffixes=('','_teto'))
_ratio312['lift_sobre_teto'] = _ratio312.lift/_ratio312.lift_max
_ratio312.to_csv(os.path.join(OUT, 'qp3_lift_teto_por_mes_v312.csv'), index=False, lineterminator='\n')

# Nulos independentes por assinante, usando todas as quedas do semestre.
_origin312 = np.datetime64('2022-01-01', 'm')
_end312 = np.datetime64('2022-07-01', 'm')
_tm312 = d.fim.values.astype('datetime64[m]')
assert np.all((_tm312 >= _origin312) & (_tm312 < _end312))
_tm312 = (_tm312-_origin312).astype(np.int64)
_sid312 = pd.factorize(d.assinante, sort=True)[0]
_ns312 = int(_sid312.max()+1)
_len312 = int((_end312-_origin312).astype(int))
_nb312 = _len312//BIN_MIN

def _detector312(tm):
    keys = np.unique((tm//BIN_MIN)*_ns312+_sid312)
    counts = np.bincount(keys//_ns312, minlength=_nb312)
    hits = np.flatnonzero(counts >= THR)
    merged = int(0 if len(hits) == 0 else 1+(np.diff(hits) > 1).sum())
    return dict(blocos=int(len(hits)), eventos_fundidos=merged, pico_assinantes=int(counts.max()))

_observed312 = _detector312(_tm312)
assert _observed312['eventos_fundidos'] == R['eventos']
_nrep312 = 10000
_nullrows312 = []
for _mode312, _seednull312 in [('minutos',312), ('dias_inteiros',313)]:
    _rn = np.random.default_rng(_seednull312)
    for _b in range(_nrep312):
        _shift = _rn.integers(0, _len312 if _mode312 == 'minutos' else _len312//1440, size=_ns312)
        if _mode312 == 'dias_inteiros':
            _shift *= 1440
        _outnull = _detector312((_tm312+_shift[_sid312]) % _len312)
        _nullrows312.append(dict(cenario=_mode312, replica=_b+1, semente=_seednull312, **_outnull))
        if (_b+1) % 2000 == 0:
            print('v3.12: nulo', _mode312, _b+1, '/', _nrep312, flush=True)
_ndf312 = pd.DataFrame(_nullrows312)
_ndf312.to_csv(os.path.join(OUT, 'detector_nulos_replicas_v312.csv.gz'), index=False, compression={'method':'gzip','mtime':0}, lineterminator='\n')
_summ312 = []
for _mode, _group in _ndf312.groupby('cenario', sort=False):
    for _metric in ['blocos','eventos_fundidos','pico_assinantes']:
        _values = _group[_metric].to_numpy()
        _mean = float(_values.mean())
        _sd = float(_values.std(ddof=1)); _se = _sd/np.sqrt(len(_values))
        _summ312.append(dict(cenario=_mode, metrica=_metric, B=len(_values),
            semente=int(_group.semente.iloc[0]), media=_mean, desvio_padrao=_sd,
            erro_MC_media=float(_se), ic95_MC_normal_inf=max(0.,float(_mean-1.96*_se)),
            ic95_MC_normal_sup=float(_mean+1.96*_se), minimo=int(_values.min()),
            maximo=int(_values.max()), q025=float(np.quantile(_values,.025)),
            mediana=float(np.median(_values)), q975=float(np.quantile(_values,.975)),
            total=int(_values.sum()), observado=_observed312[_metric]))
pd.DataFrame(_summ312).to_csv(os.path.join(OUT, 'detector_nulos_resumo_v312.csv'), index=False, lineterminator='\n')
R['qp1_nulos_sincronismo_v312'] = dict(
    observado=_observed312, todas_as_quedas=int(len(d)), replicas_por_cenario=_nrep312,
    sementes={'minutos':312,'dias_inteiros':313}, resumo=_summ312,
    interpretacao='Sensibilidade a sincronismo sob nulos especificados; nao taxa real de falsos alarmes nem teste calibrado de causalidade.',
    pressupostos='Deslocamentos circulares uniformes independentes por assinante no semestre. Minutos rompe hora/calendario; dias preserva hora e rompe mes/dia da semana; emendas circulares e nao estacionariedade limitam validade.')
R['ambiente_v312'] = R['ambiente_v311'].copy()
R['revisao_v312'] = dict(versao='3.12', protocolo_sha256=hashlib.sha256(
    Path(ROOT,'docs','historico','PROTOCOLO_V312.md').read_bytes()).hexdigest(),
    analises_exploratorias=True, nova_coleta=False, matriz_2x2_executada=False)
print('v3.12: analises concluidas em', round(time.perf_counter()-_started312,1), 's', flush=True)
