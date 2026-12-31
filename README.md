# Calor no Brasil 2023–2026 e projeção 2027

Quanto o Brasil esquentou nos últimos quatro anos em relação ao normal recente (2001–2020)?
Onde o calor pesou mais, o que o explica e o que esperar para 2027?

Estudo pessoal feito com dados abertos e reprodutível do início ao fim: o download, a análise e os gráficos.

**Página do estudo:** https://leandrorenatodossantos.github.io/calor-brasil/

![2026 por estado: NASA POWER e ERA5](saidas/clima/06_mapa_2026_nasa_era5.png)

## Principais achados

| Pergunta | Resposta | Confiança |
|---|---|---|
| Os últimos anos foram os mais quentes? | **2024 é o recorde e 2026 o segundo** desde 2001, nas duas bases de dados. Na NASA, 2023–2026 ocupam as quatro primeiras posições; no ERA5, 2023 fica em 3º e 2025 em 6º | Alta para 2024 e 2026 |
| Quanto? | 2026 ficou **entre +0,73 °C (ERA5) e +1,10 °C (NASA)** acima do normal 2001–2020 (média das 27 capitais) | Média: a magnitude depende da fonte |
| Onde? | O **Sul voltou ao normal** em 2025–2026, nas duas bases. A concentração no Norte e no Centro-Oeste aparece só na NASA | Alta para o Sul |
| Sensação térmica? | Subiu mais que a temperatura. Os dias com sensação ≥ 41 °C multiplicaram, concentrados no Norte | Média: depende do limiar e da fonte |
| Por quê? | Tendência de fundo, que acompanha o CO₂, somada ao El Niño (cerca de 2 meses de atraso) e à seca | Média: a análise é de correlação, e a causalidade vem do IPCC AR6 |
| 2027? | 1º semestre muito quente (El Niño no pico em set–nov/2026), 2º semestre mais ameno. Média anual central de +1,27 °C (faixa de 80%: +0,81 a +1,73), na escala da NASA | Baixa-média: o modelo subestimou 2023–2026 |

> **A lição de método:** as duas reanálises andam juntas (correlação 0,96 entre 2001 e 2026) e apontam
> os mesmos anos de pico. Mas o ERA5 mede cerca de dois terços do aquecimento da NASA (tendência de
> 0,25 contra 0,49 °C por década), e a diferença cresce nos anos quentes e secos. A escolha da fonte muda
> a magnitude da conclusão; por isso o estudo trabalha com faixa, e não com um número único.

> **A projeção para 2027 é estatística**, de um estudo pessoal, e não uma previsão meteorológica oficial.
> Para isso, consulte o [INMET](https://portal.inmet.gov.br/) e o [CPTEC/INPE](https://www.cptec.inpe.br/).

## Fontes de dados (todas abertas)

| Dado | Fonte | Uso |
|---|---|---|
| Temperatura, umidade, vento, chuva e radiação diárias, 2001–2026, um ponto por capital | [NASA POWER](https://power.larc.nasa.gov/) (MERRA-2/GEOS) | Base principal |
| Os mesmos dados, nas mesmas 27 capitais | [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) (ERA5/ERA5-Land, Copernicus/ECMWF) | Checagem cruzada |
| El Niño / La Niña | [NOAA CPC, Oceanic Niño Index](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt) | Fator explicativo e cenários para 2027 |
| CO₂ atmosférico | [NOAA GML, Mauna Loa](https://gml.noaa.gov/ccgg/trends/) | Tendência de fundo |
| Malha das UFs | [IBGE, API de malhas v3](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3) | Mapas |

Atribuições: os dados do ERA5 contêm informações modificadas do Copernicus Climate Change Service.
Os dados do Open-Meteo são distribuídos sob a licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Os dados da NASA POWER são do NASA Langley Research Center POWER Project.

## Método, em resumo

- **Normal:** a média de 2001–2020 do mesmo mês, na mesma capital. A **anomalia** de um dia é quanto ele ficou acima ou abaixo desse normal.
- **Brasil:** a média simples das 27 capitais, sem ponderar por área ou população. A capital representa o estado, então o interior pode ser diferente.
- **Sensação térmica:** temperatura aparente de Steadman (1994). "Perigo" é a sensação máxima ≥ 41 °C, faixa da tabela de índice de calor da NOAA/NWS, usada como régua.
- **Fatores:** regressão linear mensal (tendência + ONI com atraso + chuva + radiação + umidade).
- **Teste do modelo:** treinado só com 2001–2022, prevendo 2023–2026 com o El Niño observado. Subestimou de 0,4 a 0,8 °C por ano.
- **2027:** trajetória do ONI pelos anos análogos (ONI de set–nov acima de +1,5), com faixa que combina os cenários de El Niño e o erro do modelo.

## Como reproduzir

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt

python scripts/baixar_clima.py        # NOAA, IBGE e Open-Meteo/ERA5 (retoma de onde parou)
python scripts/baixar_clima.py nasa   # NASA POWER
jupyter nbconvert --to notebook --execute --inplace calor_brasil.ipynb
python scripts/exportar_painel_clima.py   # opcional: tabelas do painel em saidas/clima/painel/
python scripts/mapa_2026.py               # mapa de 2026, NASA × ERA5
```

A cota diária gratuita do Open-Meteo não cobre as 27 capitais num dia só. As capitais que ficarem sem dados
são baixadas na execução seguinte: o script pula as que já existem. Os dados brutos (cerca de 45 MB) não ficam no repositório.

O notebook é gerado por `scripts/montar_notebook.py` (`python scripts/montar_notebook.py calor_brasil.ipynb`):
para mudar a análise, edite o script e gere o notebook de novo.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `index.html` | Página do estudo (GitHub Pages) |
| `calor_brasil.ipynb` | A análise completa, já executada, com texto e gráficos |
| `scripts/` | Download dos dados, geração do notebook e exportação das tabelas do painel |
| `saidas/clima/` | Gráficos (PNG) e resumo em JSON |
| `saidas/clima/painel/` | Tabelas que alimentam o painel interativo |

## Limitações

- As reanálises são modelos alimentados por observações, não estações meteorológicas. O próximo passo é comparar com as estações do INMET.
- Um ponto por capital não representa o estado inteiro.
- Regiões, sensação térmica e projeção usam a NASA, que exagera os anos quentes: leia esses valores como teto.

## Licença

Código sob licença [MIT](LICENSE). Os dados pertencem às fontes citadas acima e seguem as licenças delas.
