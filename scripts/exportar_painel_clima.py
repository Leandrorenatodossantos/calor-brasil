"""Converte saidas/clima/painel.json (gerado pelo notebook 04_clima_brasil) nos
datasets do painel publicado: um JSON {rows, meta} por tabela, em saidas/clima/painel/."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
P = json.loads((RAIZ / "saidas/clima/painel.json").read_text(encoding="utf-8"))
OUT = RAIZ / "saidas/clima/painel"
OUT.mkdir(parents=True, exist_ok=True)
CODIGO = Path(__file__).read_text(encoding="utf-8")
FONTE = ("NASA POWER (MERRA-2/GEOS), diário, 1 ponto por capital; normal = média 2001–2020 "
         "do mesmo mês na mesma capital. Brasil = média simples das 27 capitais.")


def salvar(nome, rows, extra=()):
    meta = [{"label": "Fonte", "value": FONTE}, *extra,
            {"label": "Notebook", "value": "calor_brasil.ipynb"},
            {"label": "exportar_painel_clima.py", "value": CODIGO, "type": "code", "lang": "python"}]
    (OUT / f"{nome}.json").write_text(json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False), encoding="utf-8")
    print(nome, len(rows))


dias = {d["ano"]: d for d in P["dias_brasil"]}
ordem = sorted(P["brasil_ano"], key=lambda r: -r["t_media_anom"])
pos = {r["ano"]: i + 1 for i, r in enumerate(ordem)}
salvar("anual", [{"ano": r["ano"], "anom_media": round(r["t_media_anom"], 2), "anom_max": round(r["t_max_anom"], 2),
                  "anom_sens": round(r["sens_max_anom"], 2), "dias_sens41": int(dias[r["ano"]]["perigo_41"]),
                  "dias_tmax35": int(dias[r["ano"]]["tmax_35"]), "posicao": pos[r["ano"]]}
                 for r in P["brasil_ano"]])

salvar("regiao", [{"regiao": g, "ano": int(a), "anom": round(v, 2)}
                  for g, anos in P["regiao_ano"].items() for a, v in anos.items() if int(a) >= 2015])

salvar("uf", [{"uf": u["uf"], "cidade": u["cidade"], "regiao": u["regiao"], "ibge": u["ibge"],
               **{f"a{a}": v for a, v in u["anom"].items()},
               "media_23_26": round(sum(u["anom"].values()) / len(u["anom"]), 2),
               "dias41_2026": u["dias41"]["2026"], "dias41_normal": u["dias41_normal"], "prev2027": u["prev2027"]}
              for u in P["ufs"]])

reg = {u["uf"]: u["regiao"] for u in P["ufs"]}
salvar("heat", [{"uf": uf, "regiao": reg[uf], "mes": f"{m[3:]}-{m[:2]}", "anom": v}
                for uf, vals in P["heat"].items() for m, v in zip(P["heat_meses"], vals)])

oni = {o["m"]: o["v"] for o in P["oni"]}
salvar("mensal", [{"mes": r["m"], "anom": round(r["anom"], 2), "oni": oni.get(r["m"])} for r in P["mensal"]],
       [{"label": "ONI", "value": "NOAA CPC — Oceanic Niño Index, trimestre móvel centrado no mês"}])

salvar("fatores", [{"ano": r["ano"], **{k: r[k] for k in ["tendencia", "el_nino", "umidade", "radiacao", "chuva", "outros"]},
                    "total": round(sum(r[k] for k in ["tendencia", "el_nino", "umidade", "radiacao", "chuva", "outros"]), 2)}
                   for r in P["contrib"]],
       [{"label": "Modelo", "value": f"Regressão linear mensal 2001–2026: tendência + ONI (atraso {P['lag']} meses) + chuva + radiação + umidade; R² = {P['r2']}"}])

salvar("prev27", [{"mes": r["m"], "central": round(r["central"], 2), "baixo": round(r["baixo"], 2),
                   "alto": round(r["alto"], 2), "temp": r["temp"]} for r in P["prev27"]],
       [{"label": "Modelo", "value": f"Tendência + ONI com atraso de {P['lag']} meses; ONI 2027 pela trajetória dos anos análogos {P['analogos']}; faixa = cenários de El Niño ± 80% do erro anual"}])

salvar("fontes", [{"ano": r["ano"], "era5": r["ERA5"], "nasa": r["NASA"],
                   "dif": round(r["NASA"] - r["ERA5"], 2)} for r in P["cruz"] if r["ano"] >= 2001],
       [{"label": "ERA5", "value": "Open-Meteo Historical Weather API (ERA5/ERA5-Land, Copernicus) — as mesmas 27 capitais"}])

salvar("backtest", [{"ano": r["ano"], "real": r["real"], "modelo": r["modelo"], "so_tendencia": r["so_tendencia"],
                     "erro": round(r["modelo"] - r["real"], 2)} for r in P["backtest"]],
       [{"label": "Teste", "value": "Modelo treinado só com 2001–2022, prevendo 2023–2026 com o El Niño observado"}])

ba = {r["ano"]: r for r in P["brasil_ano"]}
r27 = P["resumo27"]
salvar("resumo", [{
    "atualizado": P["atualizado"],
    "anom_2026": round(ba[2026]["t_media_anom"], 2), "anom_2025": round(ba[2025]["t_media_anom"], 2),
    "var_2026_vs_2025": round(ba[2026]["t_media_anom"] - ba[2025]["t_media_anom"], 2),
    "posicao_2026": pos[2026], "ano_recorde": ordem[0]["ano"], "anom_recorde": round(ordem[0]["t_media_anom"], 2),
    "sens_2026": round(ba[2026]["sens_max_anom"], 2),
    "dias41_2026": int(dias[2026]["perigo_41"]), "dias41_normal": round(P["normal_dias"]["perigo_41"]),
    "tend_nasa": P["tend_fontes"]["NASA"], "tend_era5": P["tend_fontes"]["ERA5"],
    "co2_2001": P["co2"]["2001"], "co2_2026": P["co2"]["2026"],
    "oni_atual": P["oni_atual"], "lag": P["lag"], "r2": P["r2"],
    "prev_central": round(r27["anomalia_central"], 2), "prev_baixo": round(r27["faixa_80_baixa"], 2),
    "prev_alto": round(r27["faixa_80_alta"], 2),
}], [{"label": "CO₂", "value": "NOAA GML — Mauna Loa, média anual das médias mensais (2026 até nov)"}])
