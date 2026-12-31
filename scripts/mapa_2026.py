"""Mapa de 2026: anomalia da temperatura média por estado (capital) vs normal 2001–2020,
NASA POWER e ERA5 lado a lado, na mesma escala. Lê dados/clima/ e saidas/clima/painel/uf.json;
grava saidas/clima/06_mapa_2026_nasa_era5.png."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Polygon

DADOS, SAIDAS = Path("dados/clima"), Path("saidas/clima")


def anom_2026_era5(uf):
    d = pd.DataFrame(json.loads((DADOS / f"openmeteo_{uf}.json").read_text(encoding="utf-8"))["daily"])
    d["time"] = pd.to_datetime(d.time)
    d["mes"], d["ano"] = d.time.dt.month, d.time.dt.year
    normal = d[d.ano.between(2001, 2020)].groupby("mes").temperature_2m_mean.mean()
    d["anom"] = d.temperature_2m_mean - d.mes.map(normal)
    return d[d.ano == 2026].anom.mean()


ufs = pd.DataFrame(json.loads((SAIDAS / "painel/uf.json").read_text(encoding="utf-8"))["rows"])
ufs["nasa"] = ufs.a2026
ufs["era5"] = ufs.uf.map(anom_2026_era5).round(2)
por_ibge = ufs.set_index(ufs.ibge.astype(str))
geo = json.loads((DADOS / "ibge_ufs.geojson").read_text(encoding="utf-8"))["features"]

norm = TwoSlopeNorm(vmin=-1.0, vcenter=0.0, vmax=2.5)
cmap = plt.get_cmap("RdBu_r")
fig, eixos = plt.subplots(1, 2, figsize=(12, 6.6))
for ax, col, nome in [(eixos[0], "nasa", "NASA POWER"), (eixos[1], "era5", "ERA5 (Copernicus)")]:
    for f in geo:
        valor = por_ibge.loc[f["properties"]["codarea"], col]
        aneis = [f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]
        for poligono in aneis:
            ax.add_patch(Polygon(poligono[0], closed=True, facecolor=cmap(norm(valor)), edgecolor="white", lw=0.6))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    media = ufs[col].mean()
    ax.set_title(f"{nome}\nmédia das 27 capitais: {media:+.2f} °C".replace(".", ","), fontsize=13)

barra = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=eixos, orientation="horizontal",
                     fraction=0.045, pad=0.04, aspect=45)
barra.ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.1f}".replace(".", ",").replace("+0,0", "0"))
barra.set_label("°C acima (+) ou abaixo (−) do normal 2001–2020")
fig.suptitle("Brasil em 2026: quanto cada estado ficou acima do normal\nduas bases de dados, dois mapas",
             fontsize=15, fontweight="bold")
fig.text(0.5, 0.005, "Temperatura média anual da capital vs média 2001–2020 do mesmo mês. "
         "Dados: NASA POWER, ERA5/Copernicus via Open-Meteo, IBGE. 2026 até 29/12.",
         ha="center", fontsize=9, color="#555")
fig.savefig(SAIDAS / "06_mapa_2026_nasa_era5.png", dpi=160, bbox_inches="tight", facecolor="white")
print(ufs[["uf", "nasa", "era5"]].sort_values("nasa", ascending=False).head(6).to_string(index=False))
print(ufs[["nasa", "era5"]].mean().round(2).to_dict())
