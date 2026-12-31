import sys
import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Calor no Brasil — últimos 4 anos, sensação térmica e projeção 2027

**Pergunta:** quanto o país esquentou entre 2023 e 2026 em comparação com o normal recente
(2001–2020), onde o calor pesou mais, o que explica e o que esperar para 2027.

**Fontes (abertas):**
- Temperatura, umidade, vento, chuva e radiação diárias: NASA POWER (reanálise MERRA-2/GEOS),
  um ponto por capital (27 UFs). Checagem cruzada: Open-Meteo/ERA5 (Copernicus), mesmas 27 capitais.
- El Niño/La Niña: NOAA CPC — Oceanic Niño Index (ONI).
- CO₂ atmosférico: NOAA GML — Mauna Loa, média mensal.
- Malha das UFs e regiões: IBGE (API de malhas v3).

**Premissas:** a capital representa a UF (é uma aproximação — o interior pode diferir);
o "Brasil" é a média simples das 27 capitais; 2026 vai até o último dia publicado pela NASA (fim de dez/2026).
""")

code("""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pd.set_option("display.max_columns", None)
DADOS, SAIDAS = Path("dados/clima"), Path("saidas/clima")
SAIDAS.mkdir(parents=True, exist_ok=True)
""")

code("""
plt.rcParams.update({"figure.figsize": (11, 4.5), "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.3, "font.size": 11, "axes.titleweight": "bold"})
AZUL, CINZA, LARANJA = "#0072B2", "#94A3B8", "#E69F00"
COR_REGIAO = {"Norte": "#009E73", "Nordeste": "#E69F00", "Centro-Oeste": "#CC79A7",
              "Sudeste": "#0072B2", "Sul": "#56B4E9"}
""")

md("## Os dados foram lidos corretamente?")

code("""
NASA = {"T2M": "t_media", "T2M_MAX": "t_max", "T2M_MIN": "t_min", "RH2M": "umidade",
        "PRECTOTCORR": "chuva_mm", "ALLSKY_SFC_SW_DWN": "radiacao", "WS10M": "vento"}
capitais = pd.DataFrame(json.loads((DADOS / "capitais.json").read_text(encoding="utf-8")))

def ler_uf(uf):
    p = json.loads((DADOS / f"nasapower_{uf}.json").read_text(encoding="utf-8"))["properties"]["parameter"]
    df = pd.DataFrame({NASA[k]: v for k, v in p.items() if k in NASA}).replace(-999.0, np.nan)
    return df.rename_axis("data").reset_index().assign(uf=uf)
""")

code("""
dia = pd.concat([ler_uf(u) for u in capitais.uf], ignore_index=True)
dia["data"] = pd.to_datetime(dia["data"], format="%Y%m%d")
dia = dia.merge(capitais[["uf", "cidade", "regiao"]], on="uf")
dia["ano"], dia["mes"] = dia.data.dt.year, dia.data.dt.month
dia[["uf", "cidade", "regiao", "data", "ano", "mes", "t_media", "umidade"]].head()
""")

code("""
pd.DataFrame({"linhas": [len(dia)], "ufs": [dia.uf.nunique()], "inicio": [dia.data.min().date()],
              "fim_temperatura": [dia.dropna(subset=["t_media"]).data.max().date()],
              "fim_radiacao": [dia.dropna(subset=["radiacao"]).data.max().date()],
              "dias_por_uf_min": [dia.groupby("uf").size().min()]})
""")

code("""
dia[["t_media", "t_max", "t_min", "umidade", "vento", "chuva_mm", "radiacao"]].describe().round(1)
""")

md("""
**Sensação térmica.** A NASA não publica sensação térmica pronta; calculo a temperatura aparente de
Steadman (1994), a mesma usada pelo serviço meteorológico australiano e pelo Open-Meteo:
`sensação = T + 0,33·e − 0,70·vento − 4`, com `e` = pressão de vapor (hPa, da umidade média do dia) e
vento em m/s. A sensação **máxima** aplica a fórmula à temperatura máxima do dia.
""")

code("""
e = dia.umidade / 100 * 6.105 * np.exp(17.27 * dia.t_media / (237.7 + dia.t_media))
dia["sens_media"] = dia.t_media + 0.33 * e - 0.70 * dia.vento - 4.0
dia["sens_max"] = dia.t_max + 0.33 * e - 0.70 * dia.vento - 4.0
dia[["uf", "data", "t_max", "umidade", "vento", "sens_max"]].sample(5, random_state=2).set_index(["uf", "data"]).round(1)
""")

md("""
## Como medir "mais quente que o normal"?
Para cada capital e cada mês do ano, o **normal** é a média de 2001–2020. A **anomalia** de um dia é
quanto ele ficou acima (ou abaixo) do normal daquele mês naquela capital. Assim, um dezembro em Cuiabá
é comparado com dezembros em Cuiabá — e o fato de 2026 ainda não ter os dias 30 e 31/12 não distorce a média.
""")

code("""
VARS = ["t_media", "t_max", "t_min", "sens_media", "sens_max", "umidade", "chuva_mm", "radiacao"]
normal = dia[dia.ano.between(2001, 2020)].groupby(["uf", "mes"])[VARS].mean().add_suffix("_normal").reset_index()
dia = dia.merge(normal, on=["uf", "mes"])
for v in VARS:
    dia[f"{v}_anom"] = dia[v] - dia[f"{v}_normal"]
dia[["uf", "data", "t_media", "t_media_normal", "t_media_anom"]].sample(5, random_state=1).set_index(["uf", "data"]).round(2)
""")

md("""
## Quanto o Brasil esquentou em cada um dos últimos 4 anos?
Média das anomalias das 27 capitais, por ano. Comparação contra o normal 2001–2020 e contra o ano anterior.
""")

code("""
COLS_ANOM = ["t_media_anom", "t_max_anom", "t_min_anom", "sens_max_anom"]
anual_uf = dia.groupby(["uf", "regiao", "ano"])[COLS_ANOM + ["t_media", "sens_max"]].mean().reset_index()
brasil = anual_uf.groupby("ano")[COLS_ANOM].mean()
tab = brasil.loc[2021:].round(2)
tab["vs_ano_anterior"] = brasil.t_media_anom.diff().loc[2021:].round(2)
tab
""")

code("""
ranking = brasil.t_media_anom.rank(ascending=False).astype(int)
pd.DataFrame({"anomalia_C": brasil.t_media_anom.round(2), "posicao_desde_2001": ranking}).loc[2023:]
""")

md("""
**Duas fontes concordam?** Comparo a anomalia anual da NASA com a do ERA5 (Open-Meteo) nas 27 capitais,
ano a ano, e a posição de cada ano no ranking de cada base. Se baterem, o achado não é artefato de uma base só.
""")

code("""
def anom_era5(uf):
    d = pd.DataFrame(json.loads((DADOS / f"openmeteo_{uf}.json").read_text(encoding="utf-8"))["daily"])
    a = d.set_index(pd.to_datetime(d.time)).temperature_2m_mean.resample("YE").mean()
    a.index = a.index.year
    return a - a.loc[2001:2020].mean()
""")

code("""
ufs_era5 = sorted(p.stem.split("_")[1] for p in DADOS.glob("openmeteo_*.json"))
era5 = pd.DataFrame({u: anom_era5(u) for u in ufs_era5}).mean(axis=1)
nasa_c = anual_uf[anual_uf.uf.isin(ufs_era5)].groupby("ano").t_media_anom.mean()
cruz = pd.DataFrame({"ERA5": era5, "NASA": nasa_c}).round(2)
cruz.assign(pos_ERA5=era5.rank(ascending=False).astype(int), pos_NASA=nasa_c.rank(ascending=False).astype(int)).loc[2021:].assign(
    correlacao_2001_26=round(era5.corr(nasa_c), 2), n_capitais=len(ufs_era5))
""")

md("""
A diferença entre as fontes é constante (aí não importaria) ou cresce nos anos quentes?
""")

code("""
dif = (nasa_c - era5).round(2)
tend_fontes = {f: round(np.polyfit(v.index, v.values, 1)[0] * 10, 2) for f, v in {"ERA5": era5, "NASA": nasa_c}.items()}
pd.DataFrame({"NASA_menos_ERA5": dif}).T[[2001, 2005, 2010, 2015, 2020, 2022, 2023, 2024, 2025, 2026]].assign(
    tendencia_ERA5_C_dec=tend_fontes["ERA5"], tendencia_NASA_C_dec=tend_fontes["NASA"])
""")

code("""
fig, ax = plt.subplots()
cores = [LARANJA if a >= 2023 else CINZA for a in brasil.index]
ax.bar(brasil.index, brasil.t_media_anom, color=cores)
ax.axhline(0, color="black", lw=0.8)
ax.set_title("Temperatura média do Brasil (27 capitais): diferença para o normal 2001–2020, em °C")
ax.set_ylabel("°C acima/abaixo do normal")
fig.savefig(SAIDAS / "01_anomalia_anual_brasil.png", dpi=150, bbox_inches="tight")
""")

md("""
**Resultado:** nas duas bases, **2024 é o ano mais quente desde 2001 e 2026 o segundo**. Na NASA,
2023–2026 ocupam as quatro primeiras posições; no ERA5, 2023 fica em 3º (empatado com 2015) e 2025 em 6º. A virada de 2022 (La Niña, abaixo do normal) para 2023 é o maior salto da série.
A máxima diária e a sensação térmica subiram mais que a média: as tardes esquentaram mais que as noites.

**Ressalva de fonte, importante:** o ERA5 confirma o sentido e os anos de pico (correlação 0,96), mas mede
cerca de dois terços do aquecimento da NASA (2026: +0,73 °C contra +1,10 °C; tendência 0,25 contra
0,49 °C/década), e a diferença entre as fontes **cresce nos anos quentes e secos**. A NASA amplifica os picos.
Leia os valores da NASA como teto, o ERA5 como piso, e só os anos de pico (2024 e 2026) como robustos.
""")

md("""
## Onde o calor pesou mais — por região?
Média das capitais de cada região, anomalia da temperatura média (°C) por ano.
""")

code("""
regiao_ano = anual_uf.groupby(["regiao", "ano"]).t_media_anom.mean().unstack("ano")
regiao_ano.loc[list(COR_REGIAO), [2022, 2023, 2024, 2025, 2026]].round(2)
""")

md("""
## E por estado — mapa de calor (UF × ano)
Cada célula é a anomalia da temperatura média da capital naquele ano. Vermelho = mais quente que o normal.
""")

code("""
ordem = capitais.sort_values(["regiao", "uf"]).uf
mapa_uf_ano = anual_uf.pivot(index="uf", columns="ano", values="t_media_anom").loc[ordem, 2015:]
fig, ax = plt.subplots(figsize=(11, 9))
im = ax.imshow(mapa_uf_ano, cmap="RdBu_r", vmin=-2.5, vmax=2.5, aspect="auto")
ax.set_xticks(range(mapa_uf_ano.shape[1]), mapa_uf_ano.columns); ax.set_yticks(range(len(ordem)), ordem)
ax.grid(False); fig.colorbar(im, label="°C vs normal 2001–2020")
ax.set_title("Anomalia da temperatura média por capital")
fig.savefig(SAIDAS / "02_mapa_calor_uf_ano.png", dpi=150, bbox_inches="tight")
""")

code("""
top = anual_uf[anual_uf.ano.between(2023, 2026)].groupby(["uf", "regiao"]).t_media_anom.mean()
top.sort_values(ascending=False).round(2).to_frame("anomalia_media_2023_26").head(8)
""")

md("""
**O ERA5 vê o mesmo padrão por região?**
""")

code("""
era5_uf = pd.DataFrame({u: anom_era5(u) for u in ufs_era5}).T
era5_uf.groupby(era5_uf.index.map(capitais.set_index("uf").regiao))[[2023, 2024, 2025, 2026]].mean().round(2)
""")

md("""
**Resultado:** o **Sul foi a única região que voltou ao normal** em 2025–2026 — nas duas bases. Na NASA,
o calor se concentra no interior (Norte e Centro-Oeste passam de 1,5 °C acima do normal em 2024, com Acre
e Rondônia à frente, epicentro da seca amazônica de 2023–2024). O ERA5 não confirma essa concentração: nele
o Sudeste esquentou tanto quanto o Norte (2024: cerca de +1,0 °C nos dois). A Amazônia ocidental é onde as
fontes mais divergem; ali a magnitude é a menos confiável.
""")

md("""
## Sensação térmica: o calor que se sente subiu junto?
A sensação térmica (temperatura aparente) combina temperatura, umidade, vento e radiação.
Uso a **máxima diária** e conto os dias com sensação ≥ 41 °C — a faixa de "perigo" da tabela de
índice de calor do serviço meteorológico dos EUA (NOAA/NWS). Observação: a sensação do Open-Meteo usa a
fórmula de Steadman, próxima mas não idêntica ao índice de calor da NOAA; a faixa serve como régua.
""")

code("""
dia["perigo_41"] = dia.sens_max >= 41
dia["tmax_35"] = dia.t_max >= 35
dias = dia.groupby(["uf", "regiao", "ano"])[["perigo_41", "tmax_35"]].sum().reset_index()
dias_brasil = dias.groupby("ano")[["perigo_41", "tmax_35"]].sum()
normal_dias = dias_brasil.loc[2001:2020].mean()
dias_brasil.loc[2022:].assign(normal_perigo=normal_dias.perigo_41.round(0), normal_tmax35=normal_dias.tmax_35.round(0))
""")

code("""
sens = anual_uf.groupby("ano")[["t_media_anom", "sens_max_anom"]].mean().loc[2019:].round(2)
sens["sensacao_menos_temp"] = (sens.sens_max_anom - sens.t_media_anom).round(2)
sens
""")

code("""
dias_reg = dias.groupby(["regiao", "ano"]).perigo_41.sum().unstack("ano")
base_reg = dias_reg.loc[:, 2001:2020].mean(axis=1).round(0)
dias_reg.loc[list(COR_REGIAO), 2022:].assign(normal_2001_20=base_reg)
""")

code("""
fig, ax = plt.subplots()
ax.bar(dias_brasil.index, dias_brasil.perigo_41, color=[LARANJA if a >= 2023 else CINZA for a in dias_brasil.index])
ax.axhline(normal_dias.perigo_41, color=AZUL, ls="--", lw=1.2)
ax.text(2001, normal_dias.perigo_41 * 1.05, "média 2001–2020", color=AZUL)
ax.set_title("Dias com sensação térmica ≥ 41 °C — soma das 27 capitais")
fig.savefig(SAIDAS / "03_dias_perigo_sensacao.png", dpi=150, bbox_inches="tight")
""")

md("""
**Resultado:** os dias com sensação de "perigo" (≥ 41 °C) foram de cerca de 47 por ano (soma das capitais,
2001–2020) para centenas em 2023, 2024 e 2026 — praticamente todos no Norte, onde calor e umidade alta se somam.
A sensação subiu mais que a temperatura (diferença de ~0,5 °C contra ~0,25 °C antes): o calor que se
sente cresceu mais do que o termômetro mostra. No Sul e no Sudeste a fórmula quase nunca chega a 41 °C;
ali o indicador útil é a contagem de dias com máxima ≥ 35 °C. Contagens por limiar são sensíveis ao viés
da fonte — a NASA tende a inflá-las.
""")

md("""
## O que explica o aquecimento? (1) A tendência de fundo
Se o aquecimento é de fundo, a anomalia sobe ano a ano mesmo descontando as oscilações.
Comparo a tendência da temperatura com a do CO₂ no mesmo período.
""")

code("""
co2 = pd.read_csv(DADOS / "noaa_co2_mlo.csv", comment="#")
co2_ano = co2[co2.year >= 2001].groupby("year").average.mean()
coef = np.polyfit(brasil.index, brasil.t_media_anom, 1)
pd.DataFrame({"tendencia_C_por_decada": [round(coef[0] * 10, 2)],
              "co2_2001_ppm": [round(co2_ano.loc[2001], 1)], "co2_2026_ppm": [round(co2_ano.loc[2026], 1)],
              "corr_temp_co2": [round(np.corrcoef(brasil.loc[co2_ano.index].t_media_anom, co2_ano)[0, 1], 2)]})
""")

md("""
## (2) O El Niño — com quantos meses de atraso ele chega ao Brasil?
O ONI mede o aquecimento do Pacífico equatorial. Valores ≥ +0,5 = El Niño; ≤ −0,5 = La Niña.
Correlação entre o ONI e a anomalia mensal do Brasil, com 0 a 6 meses de defasagem.
""")

code("""
oni = pd.read_csv(DADOS / "noaa_oni.txt", sep=r"\\s+")
oni["mes"] = oni.SEAS.map({s: i + 1 for i, s in enumerate(["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"])})
oni["data"] = pd.to_datetime(dict(year=oni.YR, month=oni.mes, day=1))
oni = oni.set_index("data").ANOM.rename("oni")
oni.tail(4).to_frame()
""")

code("""
mensal = dia.groupby(dia.data.dt.to_period("M"))[[c for c in dia.columns if c.endswith("_anom")]].mean()
mensal.index = mensal.index.to_timestamp()
corr_lag = {k: round(mensal.t_media_anom.corr(oni.shift(k).reindex(mensal.index)), 2) for k in range(7)}
pd.DataFrame(corr_lag, index=["correlacao"]).rename(columns=lambda k: f"{k} meses")
""")

md("""
## (3) Quanto de cada ano quente se explica por tendência, El Niño e tempo seco/ensolarado?
Modelo simples sobre a anomalia mensal (2001–2026): tendência no tempo + El Niño (com o atraso
de maior correlação) + chuva + radiação solar + umidade. As contribuições somadas por ano mostram
"de onde veio" o calor. Chuva e radiação são em parte *efeito* do próprio El Niño (seca, céu limpo):
são o canal local, não causas independentes.
""")

code("""
LAG = max(corr_lag, key=corr_lag.get)
X = pd.DataFrame({"tendencia": (mensal.index.year - 2001) + (mensal.index.month - 1) / 12,
                  "el_nino": oni.shift(LAG).reindex(mensal.index).values,
                  "chuva": mensal.chuva_mm_anom, "radiacao": mensal.radiacao_anom, "umidade": mensal.umidade_anom},
                 index=mensal.index)
ok = X.notna().all(axis=1) & mensal.t_media_anom.notna()
A = np.column_stack([np.ones(ok.sum()), X[ok]])
beta, *_ = np.linalg.lstsq(A, mensal.t_media_anom[ok], rcond=None)
pd.Series(beta, index=["constante"] + list(X.columns)).round(3).to_frame("efeito_por_unidade")
""")

code("""
y = mensal.t_media_anom[ok]
ajuste = A @ beta
r2 = 1 - ((y - ajuste) ** 2).sum() / ((y - y.mean()) ** 2).sum()
contrib = (X[ok] - X[ok].mean()) * beta[1:]
contrib["outros"] = y - ajuste
contrib_ano = contrib.groupby(contrib.index.year).mean().loc[2022:].round(2)
contrib_ano.assign(total=contrib_ano.sum(axis=1).round(2), r2_modelo=round(r2, 2))
""")

code("""
fig, ax = plt.subplots()
cores_f = {"tendencia": "#D55E00", "el_nino": LARANJA, "chuva": "#56B4E9", "radiacao": "#F0E442", "umidade": "#009E73", "outros": CINZA}
contrib_ano.plot.bar(stacked=True, ax=ax, color=[cores_f[c] for c in contrib_ano.columns], width=0.7)
ax.axhline(0, color="black", lw=0.8); ax.set_xlabel("")
ax.set_title("De onde veio a anomalia de cada ano (°C, relativo à média 2001–2026)")
ax.legend(ncol=6, loc="upper left", fontsize=9)
fig.savefig(SAIDAS / "04_fatores_por_ano.png", dpi=150, bbox_inches="tight")
""")

md("""
**Resultado — os fatores, em ordem:**
1. **Aquecimento de fundo:** a tendência de longo prazo responde por ~0,2–0,3 °C de cada ano recente e
   acompanha a subida do CO₂ (de 371 para 429 ppm desde 2001). O vínculo causal não sai desta correlação:
   vem do IPCC AR6, Grupo de Trabalho I, Resumo para Formuladores de Políticas, A.1 (ago/2021) — é
   "inequívoco" que a influência humana aqueceu atmosfera, oceano e terra.
2. **El Niño:** chega ao Brasil com ~2 meses de atraso e soma ~0,28 °C por ponto do índice. Pesou em 2023–2024.
3. **Ar seco (seca):** a umidade abaixo do normal foi o maior impulso de 2024–2026. Seca e céu limpo são em
   parte efeito do próprio El Niño e retroalimentam o calor.
4. **Não medidos aqui (hipóteses):** desmatamento e queimadas (reduzem a umidade regional), ilhas de calor
   urbanas e o aquecimento do Atlântico tropical. Exigem outros dados para quantificar.

O modelo explica ~77% da variação mensal. "Outros" é o que sobra — variabilidade do tempo.
""")

md("""
## Previsão para 2027: o modelo acerta quando testado no passado?
Antes de prever, testo: modelo treinado só com 2001–2022 (tendência + El Niño com atraso), usando o
El Niño que de fato ocorreu, prevê 2023–2026. Comparo com uma régua ingênua (só tendência).
Chuva/radiação/umidade ficam de fora porque não são conhecidas com antecedência.
""")

code("""
def ajustar(y, X):
    A = np.column_stack([np.ones(len(X)), X])
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    return b

def prever(b, X):
    return np.column_stack([np.ones(len(X)), X]) @ b
""")

code("""
Xp = X[["tendencia", "el_nino"]]
okp = Xp.notna().all(axis=1) & mensal.t_media_anom.notna()
treino, teste = okp & (Xp.index.year <= 2022), okp & (Xp.index.year >= 2023)
b_full = ajustar(mensal.t_media_anom[treino], Xp[treino])
b_tend = ajustar(mensal.t_media_anom[treino], Xp.loc[treino, ["tendencia"]])
bt = pd.DataFrame({"real": mensal.t_media_anom[teste], "modelo": prever(b_full, Xp[teste]),
                   "so_tendencia": prever(b_tend, Xp.loc[teste, ["tendencia"]])}, index=Xp.index[teste])
bt_ano = bt.groupby(bt.index.year).mean().round(2)
bt_ano.assign(erro_modelo=(bt_ano.modelo - bt_ano.real).round(2), erro_tendencia=(bt_ano.so_tendencia - bt_ano.real).round(2))
""")

md("""
**Resultado:** treinado até 2022, o modelo **subestimou 2023–2026 em 0,4–0,8 °C por ano**, mesmo sabendo o
El Niño que ocorreu. Errou menos que a régua de só tendência, mas o salto recente foi maior do que o histórico
explica. Parte é seca extrema e parte, possivelmente, o exagero da fonte. Consequência prática: a previsão
de 2027 tende a sair **baixa** — a ponta alta da faixa é plausível.
""")

md("""
## Qual El Niño esperar em 2027?
Não invento o ONI futuro: uso os **anos análogos** — anos em que o ONI de set–nov passou de +1,5 —
e vejo como o índice evoluiu nos 12 meses seguintes. A média dá o cenário central; o mínimo e o
máximo dos análogos dão a faixa.
""")

code("""
son = oni[oni.index.month == 10]
analogos = [d.year for d, v in son.items() if v >= 1.5 and d.year < 2025]
traj = pd.DataFrame({a: (oni[f"{a}-11":f"{a + 1}-12"] - son[f"{a}"].iloc[0]).values for a in analogos},
                    index=range(1, 15))
traj.round(2).T
""")

code("""
oni_atual = oni.iloc[-1]
oni_2027 = pd.DataFrame({"central": oni_atual + traj.mean(axis=1), "baixo": oni_atual + traj.min(axis=1),
                         "alto": oni_atual + traj.max(axis=1)})
oni_2027.index = pd.date_range(oni.index[-1] + pd.DateOffset(months=1), periods=14, freq="MS")
oni_2027.round(2).T
""")

md("""
## Previsão 2027 — Brasil
Modelo final treinado em 2001–2026. O El Niño entra com o atraso de maior correlação (os primeiros
meses de 2027 usam o ONI já observado de 2026). A faixa de incerteza combina o erro típico do modelo
(intervalo de 80%) com os cenários de El Niño.
""")

code("""
b_final = ajustar(mensal.t_media_anom[okp], Xp[okp])
oni_ext = {k: pd.concat([oni, oni_2027[k]]) for k in oni_2027}
datas27 = pd.date_range("2027-01-01", periods=12, freq="MS")
t27 = (datas27.year - 2001) + (datas27.month - 1) / 12
cen = {k: prever(b_final, np.column_stack([t27, oni_ext[k].shift(LAG).reindex(datas27).values])) for k in oni_ext}
resid_ano = (mensal.t_media_anom[okp] - prever(b_final, Xp[okp])).groupby(mensal.index[okp].year).mean().std()
resid_ano.round(3)
""")

code("""
normal_mes = dia[dia.ano.between(2001, 2020)].groupby(["uf", "mes"]).t_media.mean().groupby("mes").mean()
prev27 = pd.DataFrame({k: v for k, v in cen.items()}, index=datas27)
prev27["temp_prevista"] = normal_mes.values + prev27.central
prev27.round(2)
""")

code("""
z = 1.2816
resumo27 = pd.DataFrame({
    "anomalia_central": [prev27.central.mean()],
    "faixa_80_baixa": [prev27.baixo.mean() - z * resid_ano],
    "faixa_80_alta": [prev27.alto.mean() + z * resid_ano],
    "anomalia_2026_real": [brasil.t_media_anom.loc[2026]],
    "recorde_desde_2001": [brasil.t_media_anom.max()]}).round(2)
resumo27
""")

code("""
fig, ax = plt.subplots()
hist = mensal.t_media_anom.loc["2023":]
ax.plot(hist.index, hist, color=AZUL, lw=1.6, label="observado")
ax.plot(prev27.index, prev27.central, color=LARANJA, lw=2, label="previsão central 2027")
ax.fill_between(prev27.index, prev27.baixo - z * resid_ano, prev27.alto + z * resid_ano, color=LARANJA, alpha=0.2, label="faixa 80% + cenários El Niño")
ax.axhline(0, color="black", lw=0.8); ax.legend(loc="upper left")
ax.set_title("Anomalia mensal da temperatura do Brasil (°C vs 2001–2020) e projeção 2027")
fig.savefig(SAIDAS / "05_previsao_2027.png", dpi=150, bbox_inches="tight")
""")

md("""
## Previsão 2027 por estado (para o mapa)
Mesmo modelo, ajustado capital por capital.
""")

code("""
def prever_uf(uf):
    s = dia[dia.uf == uf].groupby(dia.data.dt.to_period("M")).t_media_anom.mean()
    s.index = s.index.to_timestamp()
    m = Xp.loc[s.index].notna().all(axis=1) & s.notna()
    b = ajustar(s[m], Xp.loc[s.index][m])
    return prever(b, np.column_stack([t27, oni_ext["central"].shift(LAG).reindex(datas27).values])).mean()

prev_uf = pd.Series({u: prever_uf(u) for u in capitais.uf}, name="anomalia_2027")
prev_uf.sort_values(ascending=False).round(2).to_frame().head(8)
""")

md("""
**Resultado:** o El Niño está no pico (ONI +2,73 em set–nov/2026, bem acima do limiar de +0,5 da NOAA CPC).
Nos anos análogos, o índice cai até a neutralidade por volta do meio do ano seguinte, com tendência a
La Niña no fim. Com o atraso de ~2 meses, o **1º semestre de 2027 deve ser o mais quente** (~+1,7 °C)
e o 2º semestre arrefece em direção a ~+0,8 °C. Média anual central de **+1,27 °C (faixa de 80%: +0,81 a +1,73)**
→ provável segundo ano mais quente desde 2001, com chance real de recorde, dado o viés para baixo do teste.
O modelo usa a NASA: em termos de ERA5, a magnitude esperada é menor (cerca de dois terços), a ordem não muda.
Norte e Centro-Oeste seguem na frente.

**Isto é projeção estatística, não previsão meteorológica oficial.** Para decisão, cruzar com o prognóstico
climático do INMET e do CPTEC/INPE e com o boletim ENSO da NOAA CPC.
""")

md("## Exportar o resumo para o painel")

code("""
ufs_ids = pd.DataFrame(json.loads((DADOS / "ibge_ufs_ids.json").read_text(encoding="utf-8")))
mes_uf = dia[dia.ano >= 2023].groupby(["uf", dia.data.dt.strftime("%m/%Y")]).t_media_anom.mean().unstack()
mes_uf = mes_uf[sorted(mes_uf.columns, key=lambda m: (m[3:], m[:2]))]
por_uf = anual_uf[anual_uf.ano >= 2023].pivot(index="uf", columns="ano", values="t_media_anom")
dias_uf = dias[dias.ano >= 2023].pivot(index="uf", columns="ano", values="perigo_41")
dias_uf_base = dias[dias.ano <= 2020].groupby("uf").perigo_41.mean()
mes_uf.shape, por_uf.shape
""")

code("""
painel = {
    "atualizado": dia.dropna(subset=["t_media"]).data.max().strftime("%d/%m/%Y"),
    "brasil_ano": brasil.round(3).reset_index().to_dict("records"),
    "dias_brasil": dias_brasil.reset_index().to_dict("records"),
    "normal_dias": normal_dias.round(1).to_dict(),
    "regiao_ano": {r: regiao_ano.loc[r].round(3).to_dict() for r in COR_REGIAO},
    "ufs": [dict(uf=r.uf, cidade=r.cidade, regiao=r.regiao, ibge=int(ufs_ids.set_index("sigla").id[r.uf]),
                 anom={int(a): round(por_uf.loc[r.uf, a], 2) for a in por_uf.columns},
                 dias41={int(a): int(dias_uf.loc[r.uf, a]) for a in dias_uf.columns},
                 dias41_normal=round(dias_uf_base[r.uf], 1), prev2027=round(prev_uf[r.uf], 2))
            for r in capitais.itertuples()],
    "heat_meses": list(mes_uf.columns),
    "heat": {u: [round(v, 2) for v in mes_uf.loc[u]] for u in mes_uf.index},
}
""")

code("""
painel.update({
    "mensal": [{"m": d.strftime("%Y-%m"), "anom": round(v, 3)} for d, v in mensal.t_media_anom.loc["2019":].dropna().items()],
    "cruz": cruz.reset_index(names="ano").dropna().to_dict("records"),
    "oni": [{"m": d.strftime("%Y-%m"), "v": float(v)} for d, v in oni.loc["2019":].items()],
    "co2": {int(a): round(v, 1) for a, v in co2_ano.items()},
    "tendencia_decada": round(coef[0] * 10, 3), "tend_fontes": tend_fontes, "lag": int(LAG), "corr_lag": corr_lag, "r2": round(r2, 3),
    "contrib": contrib_ano.reset_index(names="ano").to_dict("records"),
    "backtest": bt_ano.reset_index(names="ano").to_dict("records"),
    "analogos": analogos, "oni_atual": float(oni_atual),
    "prev27": [{"m": d.strftime("%Y-%m"), "central": round(r.central, 3), "baixo": round(r.baixo - z * resid_ano, 3),
                "alto": round(r.alto + z * resid_ano, 3), "temp": round(r.temp_prevista, 2)} for d, r in prev27.iterrows()],
    "resumo27": resumo27.iloc[0].to_dict(),
})
(SAIDAS / "painel.json").write_text(json.dumps(painel, ensure_ascii=False, default=float), encoding="utf-8")
len(json.dumps(painel, default=float))
""")

md("""
## Conclusões

| Pergunta | Resposta | Confiança |
|---|---|---|
| O Brasil esquentou nos últimos 4 anos? | Sim — 2024 recorde e 2026 segundo desde 2001 nas duas bases; os 4 anos no topo só na NASA | Alta para 2024 e 2026 (duas fontes) |
| Quanto? | 2026: entre +0,73 °C (ERA5) e +1,10 °C (NASA) vs 2001–2020, 27 capitais | Média — magnitude depende da fonte |
| Onde? | Sul voltou ao normal em 2025–26 (duas fontes); concentração no Norte/Centro-Oeste só na NASA | Alta para o Sul; baixa para o resto |
| Sensação térmica? | Subiu mais que a temperatura; dias ≥ 41 °C multiplicaram, concentrados no Norte | Média — sensível a limiar e fonte |
| Por quê? | Tendência de fundo (CO₂) + El Niño (2 meses de atraso) + seca/ar seco | Média — correlação; causalidade via IPCC AR6 |
| 2027? | 1º semestre muito quente (El Niño no pico), 2º semestre arrefece; ano ~+1,3 °C (+0,8 a +1,7) | Baixa-média — modelo subestimou o passado |

**Próximo passo para firmar a magnitude:** refazer regiões, sensação térmica e projeção com o ERA5 como fonte
principal (hoje o ERA5 entra só na checagem da média anual) e comparar com estações do INMET.
""")

nb = nbf.v4.new_notebook()
nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, sys.argv[1])
print(len(cells), "células")
