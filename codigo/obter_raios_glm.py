"""Gera dados/raios_glm_2022H1.csv a partir do produto público GOES-16 GLM-L2-LCFA (NOAA, bucket noaa-goes16 na AWS).

Procedimento usado no artigo:
  1. para cada arquivo de 20 s dos dias 1 a 182 de 2022 (UTC; cobre todo o semestre em UTC-3), lê flash_lat, flash_lon,
     flash_time_offset_of_first_event e flash_quality_flag;
  2. mantém os relâmpagos com flash_quality_flag == 0 (99,8% do total) numa caixa de ±1° em torno do centro;
  3. calcula a distância (haversine) ao centro da área atendida e mantém os relâmpagos a até 50 km;
  4. grava hora truncada ao minuto (UTC-3, horário de Brasília) e faixa de distância em km (25 para <=25 km; 50 para
     25-50 km), sem coordenadas e sem distâncias exatas que permitam trilaterar o centro.

O centro da área atendida NÃO é publicado, porque identificaria os municípios. Para reproduzir com outra área, informe
--centro LAT LON. Os dias 15 e 144 do ano têm arquivos faltantes no próprio repositório da NOAA (89% e 76%).
Uso: python3 codigo/obter_raios_glm.py --centro LAT LON [--dias 1 182] [--saida dados/raios_glm_2022H1.csv]
Requer: h5py, numpy, pandas. Leva cerca de 1 h com conexão comum (≈780 mil arquivos).
"""
import argparse, io, re, datetime as dt, concurrent.futures as cf, urllib.request
import h5py, numpy as np, pandas as pd

B = 'https://noaa-goes16.s3.amazonaws.com/'

def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r: return r.read()
        except Exception:
            if i == tries - 1: raise

def keys(day, hour):
    x = get(f'{B}?list-type=2&prefix=GLM-L2-LCFA/2022/{day:03d}/{hour:02d}/').decode()
    return re.findall(r'<Key>([^<]+)</Key>', x)

def parse(k, lat0, lon0):
    f = h5py.File(io.BytesIO(get(B + k)), 'r')
    lat = f['flash_lat'][:].astype(float); lon = f['flash_lon'][:].astype(float); q = f['flash_quality_flag'][:]
    m = (np.abs(lat - lat0) <= 1) & (np.abs(lon - lon0) <= 1) & (q == 0)
    if not m.any(): return []
    to = f['flash_time_offset_of_first_event']
    off = to[:].astype(np.uint16).astype(float) * to.attrs['scale_factor'][0] + to.attrs['add_offset'][0]
    t0 = dt.datetime.strptime(f.attrs['time_coverage_start'].decode()[:19], '%Y-%m-%dT%H:%M:%S')
    return [(t0 + dt.timedelta(seconds=float(s)), a, o) for s, a, o in zip(off[m], lat[m], lon[m])]

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--centro', nargs=2, type=float, required=True, metavar=('LAT', 'LON'))
    ap.add_argument('--dias', nargs=2, type=int, default=[1, 182])
    ap.add_argument('--saida', default='dados/raios_glm_2022H1.csv')
    a = ap.parse_args(); lat0, lon0 = a.centro
    rows = []
    for d in range(a.dias[0], a.dias[1] + 1):
        ks = [k for h in range(24) for k in keys(d, h)]
        with cf.ThreadPoolExecutor(48) as ex:
            for r in ex.map(lambda k: parse(k, lat0, lon0), ks): rows += r
        print(d, len(ks), len(rows), flush=True)
    G = pd.DataFrame(rows, columns=['utc', 'lat', 'lon'])
    la1, lo1 = np.radians([lat0, lon0]); la2 = np.radians(G.lat.values); lo2 = np.radians(G.lon.values)
    G['dist_km'] = 2 * 6371 * np.arcsin(np.sqrt(np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2))
    G = G[G.dist_km <= 50].copy()
    G['hora'] = (G.utc - pd.Timedelta(hours=3)).dt.floor('min')
    G['dist_km'] = np.where(G.dist_km <= 25.0, 25, 50)
    G[['hora', 'dist_km']].sort_values('hora').to_csv(a.saida, index=False, date_format='%Y-%m-%d %H:%M', lineterminator='\n')
