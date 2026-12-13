"""Nulo de coincidencia por blocos diarios: implementacao comum desde v3.14.
Operacoes identicas a funcao publicada na v3.13; RNG recebido explicitamente.
"""
import numpy as np

def cobertura_blocos(sub_df, hit_fn, limites, deslocamentos, replicas, rng):
    times = sub_df.t.values.astype('datetime64[ns]')
    w_dr = sub_df.drops.values.astype(np.int64)
    tot_ev = len(times); tot_dr = int(w_dr.sum())
    obs_m = hit_fn(times)
    obs_ev = int(obs_m.sum()); obs_dr = int((obs_m * w_dr).sum())
    days = times.astype('datetime64[D]'); udays = np.unique(days)
    all_t = np.concatenate([times + np.timedelta64(int(k), 'D') for k in deslocamentos])
    all_h = hit_fn(all_t).reshape(len(deslocamentos), tot_ev)
    all_ok = ((all_t >= limites[0]) & (all_t < limites[1])).reshape(len(deslocamentos), tot_ev)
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
    idx = (rng.random((replicas, len(udays))) * lns).astype(int)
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
    bi_d = rng.integers(0, len(udays), size=(replicas, len(udays)))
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

