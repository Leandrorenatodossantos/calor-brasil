"""Baixa os dados brutos do notebook 04_clima_brasil para dados/clima/.

Fontes (todas abertas, sem chave):
- Open-Meteo Historical Weather API (reanálise ERA5/ERA5-Land, Copernicus/ECMWF)
- NOAA CPC — Oceanic Niño Index (ONI)
- NOAA GML — CO2 mensal em Mauna Loa
- IBGE — malha das UFs (API de malhas v3)
"""
import json
import time
from pathlib import Path

import requests

DESTINO = Path(__file__).resolve().parents[1] / "dados" / "clima"
DESTINO.mkdir(parents=True, exist_ok=True)

CAPITAIS = [
    ("AC", "Rio Branco", "Norte", -9.975, -67.825),
    ("AM", "Manaus", "Norte", -3.119, -60.022),
    ("AP", "Macapá", "Norte", 0.034, -51.069),
    ("PA", "Belém", "Norte", -1.456, -48.502),
    ("RO", "Porto Velho", "Norte", -8.761, -63.900),
    ("RR", "Boa Vista", "Norte", 2.820, -60.672),
    ("TO", "Palmas", "Norte", -10.184, -48.333),
    ("AL", "Maceió", "Nordeste", -9.666, -35.735),
    ("BA", "Salvador", "Nordeste", -12.971, -38.501),
    ("CE", "Fortaleza", "Nordeste", -3.732, -38.527),
    ("MA", "São Luís", "Nordeste", -2.530, -44.303),
    ("PB", "João Pessoa", "Nordeste", -7.120, -34.845),
    ("PE", "Recife", "Nordeste", -8.048, -34.877),
    ("PI", "Teresina", "Nordeste", -5.092, -42.804),
    ("RN", "Natal", "Nordeste", -5.795, -35.209),
    ("SE", "Aracaju", "Nordeste", -10.947, -37.073),
    ("DF", "Brasília", "Centro-Oeste", -15.794, -47.882),
    ("GO", "Goiânia", "Centro-Oeste", -16.686, -49.265),
    ("MS", "Campo Grande", "Centro-Oeste", -20.469, -54.620),
    ("MT", "Cuiabá", "Centro-Oeste", -15.601, -56.097),
    ("ES", "Vitória", "Sudeste", -20.315, -40.312),
    ("MG", "Belo Horizonte", "Sudeste", -19.917, -43.934),
    ("RJ", "Rio de Janeiro", "Sudeste", -22.907, -43.173),
    ("SP", "São Paulo", "Sudeste", -23.550, -46.633),
    ("PR", "Curitiba", "Sul", -25.428, -49.273),
    ("RS", "Porto Alegre", "Sul", -30.035, -51.218),
    ("SC", "Florianópolis", "Sul", -27.595, -48.548),
]

VARIAVEIS = ",".join([
    "temperature_2m_mean", "temperature_2m_max", "temperature_2m_min",
    "apparent_temperature_mean", "apparent_temperature_max",
    "relative_humidity_2m_mean", "precipitation_sum",
    "shortwave_radiation_sum", "wind_speed_10m_max",
])


def baixar(url, arquivo, **params):
    r = requests.get(url, params=params, timeout=180)
    r.raise_for_status()
    (DESTINO / arquivo).write_bytes(r.content)
    print(f"ok  {arquivo}  {len(r.content)/1024:.0f} KB")


def capitais():
    (DESTINO / "capitais.json").write_text(json.dumps(
        [dict(uf=u, cidade=c, regiao=g, lat=la, lon=lo) for u, c, g, la, lo in CAPITAIS],
        ensure_ascii=False, indent=1), encoding="utf-8")
    for uf, _, _, lat, lon in CAPITAIS:
        arq = f"openmeteo_{uf}.json"
        if (DESTINO / arq).exists():
            continue
        for tentativa in range(4):
            try:
                baixar("https://archive-api.open-meteo.com/v1/archive", arq,
                       latitude=lat, longitude=lon, start_date="2001-01-01",
                       end_date="2026-12-29", daily=VARIAVEIS,
                       timezone="America/Sao_Paulo")
                break
            except requests.HTTPError as e:
                print(f"erro {uf}: {e}; aguardando")
                time.sleep(65)
        time.sleep(8)


def nasa_power():
    """Fonte principal (Open-Meteo esgota a cota diária com 26 anos x 27 capitais)."""
    for uf, _, _, lat, lon in CAPITAIS:
        arq = f"nasapower_{uf}.json"
        if (DESTINO / arq).exists():
            continue
        baixar("https://power.larc.nasa.gov/api/temporal/daily/point", arq,
               parameters="T2M,T2M_MAX,T2M_MIN,RH2M,QV2M,PRECTOTCORR,ALLSKY_SFC_SW_DWN,WS10M",
               community="AG", latitude=lat, longitude=lon,
               start="20010101", end="20261229", format="JSON")
        time.sleep(2)


if __name__ == "__main__":
    import sys
    if "nasa" in sys.argv:
        nasa_power()
        sys.exit()
    baixar("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt", "noaa_oni.txt")
    baixar("https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv", "noaa_co2_mlo.csv")
    baixar("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR", "ibge_ufs.geojson",
           formato="application/vnd.geo+json", qualidade="minima", intrarregiao="UF")
    baixar("https://servicodados.ibge.gov.br/api/v1/localidades/estados", "ibge_ufs_ids.json")
    capitais()
