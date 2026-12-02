# Geoglifos do Acre

[English](README.md) · [Русский](README.ru.md) · **Português (Brasil)**

[**Site do projeto**](https://acre.foxrend.com/) · [**Abrir o atlas interativo de imagens de satélite**](https://acre.foxrend.com/map/)

O **Geoglyph Tracer** é um editor para analisar vestígios pouco visíveis de estruturas de terra em imagens de satélite. O aplicativo sugere contornos que podem ser corrigidos manualmente e exportados como máscara binária. A imagem de exemplo do Acre permite experimentar todas as etapas localmente.

## Mapa da área de estudo

[![Mapa da área de estudo no sudoeste da Amazônia, incluindo o Acre e o sul do Amazonas](docs/images/study-area.png)](https://acre.foxrend.com/map/)

*Área de estudo da Figura 1 de [Pärssinen et al., Nature (2026)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13558069/), conforme reproduzida no site do projeto, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Clique no mapa para abrir o atlas.*

O Acre fica no sudoeste do Brasil e faz fronteira com o Peru e a Bolívia. Muitos dos recintos registrados ficam no leste do estado, sobretudo perto dos rios Acre e Iquiri. O atlas também cobre o sul do Amazonas e permite comparar versões dos mosaicos de satélite da Esri. A data da versão indica quando o mosaico foi publicado. A captura das imagens pode ser anterior. [Wikipédia · Acre](https://pt.wikipedia.org/wiki/Acre) · [IPHAN · Patrimônio arqueológico do Acre](https://www.gov.br/iphan/pt-br/superintendencias/acre/patrimonio-arqueologico-no-ac)

## Estruturas de terra e sua descoberta

Os geoglifos são estruturas de terra construídas por povos indígenas no período pré-colonial. Valas e muretas formam círculos, quadrados e recintos compostos. Alguns sítios são ligados por caminhos ou valas retilíneas. Entre os usos propostos estão cerimônias, reuniões e moradia. A interpretação varia conforme o sítio. [Lista Indicativa da UNESCO](https://whc.unesco.org/en/tentativelists/5999/)

| Quando | O que foi documentado |
| --- | --- |
| **Década de 1970** | Ondemar Dias registrou alguns dos primeiros exemplos no Acre durante um levantamento arqueológico na bacia amazônica. [IPHAN](https://www.gov.br/iphan/pt-br/superintendencias/acre/patrimonio-arqueologico-no-ac) |
| **2015** | O Brasil incluiu os Geoglifos do Acre na Lista Indicativa do Patrimônio Mundial da UNESCO. [UNESCO](https://whc.unesco.org/en/tentativelists/5999/) |
| **2017** | Um estudo registrou **mais de 450 recintos** em cerca de **13.000 km²** no Acre. Evidências do solo e da vegetação apontaram para o manejo da floresta durante longos períodos. [Watling et al., PNAS](https://pmc.ncbi.nlm.nih.gov/articles/PMC5338430/) |
| **2023** | Um projeto combinou um modelo regional de probabilidade de ocorrência de sítios com análise visual de imagens e relatou **13 novos geoglifos**. [Walker et al., PeerJ](https://pmc.ncbi.nlm.nih.gov/articles/PMC10069417/) |
| **2026** | Um estudo com LiDAR aéreo estimou **24.000 a 30.000 estruturas de terra** de diferentes tipos numa área mais ampla do sudoeste amazônico. Trata-se de uma extrapolação regional baseada no levantamento e em registros anteriores. [Pärssinen et al., Nature](https://pmc.ncbi.nlm.nih.gov/articles/PMC13558069/) |

![Modelos de relevo obtidos por LiDAR mostrando muretas, valas e caminhos](docs/images/lidar.png)

*O LiDAR aéreo permite observar o relevo sob o dossel da floresta. Figura recortada de [Pärssinen et al., Nature (2026)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13558069/), via site do projeto, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

## Da imagem de satélite à máscara

| Imagem de entrada | Contornos traçados | Máscara binária PNG |
| --- | --- | --- |
| ![Imagem de satélite com vestígios geométricos pouco visíveis](docs/images/detection-input.webp) | ![Contornos em ciano e trecho parcial em magenta na mesma imagem](docs/images/detection-overlay.webp) | ![Traços brancos sobre fundo preto na máscara binária exportada](docs/images/acre-sample-mask.png) |

A imagem de **1077 × 863 pixels** mostra um recinto quase quadrado com contornos internos e um trecho inclinado e incompleto abaixo, à direita. A imagem e a sobreposição vêm do [exemplo de segmentação do site](https://acre.foxrend.com/#method). A máscara foi gerada pelo detector com a imagem de referência incluída no aplicativo.

## Geoglyph Tracer em uso

![Janela do Geoglyph Tracer no Windows com dois grupos de contornos na imagem do Acre](docs/images/geoglyph-tracer.jpg)

*O editor no Windows com as ferramentas de traçado, a imagem do Acre e os dois grupos detectados. [Captura original no site do projeto](https://acre.foxrend.com/assets/geoglyph-tracer.jpg).*

## Como executar no Windows

Instale o Python 3.10 ou mais recente com Tcl/Tk. Na pasta do repositório, execute `start_geoglyph.bat`. O script instala as dependências que faltarem na primeira execução. O processamento das imagens é local.

```powershell
python -m pip install -r geoglyph_app/requirements.txt
python geoglyph_app/app.py
```

A interface abre em inglês. Use o menu **Language** para mudar para português do Brasil ou russo.

1. Clique em **Exemplo** ou abra, arraste ou cole uma imagem. A detecção começa automaticamente.
2. Use **Traçar** para ajustar os trechos às linhas visíveis e **Borracha** para remover marcas. **Ctrl+Z** desfaz a edição. Use a roda do mouse para alterar o zoom.
3. Clique em **Máscara PNG** para exportar uma máscara binária com as dimensões da imagem original. O fundo tem valor 0 e os traços marcados têm valor 255. O menu **Arquivo** também permite exportar uma sobreposição colorida.

## Como a detecção funciona

Na imagem de exemplo do Acre, o aplicativo compara características locais com a referência e refina os traços conhecidos com filtros direcionais. Em outras imagens, busca linhas longas e quase paralelas e as agrupa em possíveis contornos. A opção **Processamento → Buscar na imagem inteira** também roda essa busca no exemplo do Acre.

O aplicativo usa Python, OpenCV, NumPy, SciPy e Tkinter. Ao subtrair o fundo local, uma faixa estreita e clara fica mais visível. Os filtros direcionais ajudam a realçar respostas fracas ao longo da mesma linha. Um par de linhas quase paralelas ou uma sequência de lados conectados dá mais contexto sobre a forma do que uma única faixa clara.

Estradas, marcas de pneus, limites de terrenos e vegetação podem gerar sinais semelhantes. Compare os trechos duvidosos com imagens de outras datas, dados de relevo ou registros arqueológicos publicados. A máscara PNG usa as coordenadas de pixel da imagem de entrada. Para colocá-la em um SIG, use o georreferenciamento da imagem original.

## Referências

- [James Q. Jacobs · Imagens e acervo de geoglifos da Amazônia](https://www.jqjacobs.net/archaeology/geoglyph.html)
- [Geoglifos do Acre · Proposta brasileira na Lista Indicativa da UNESCO](https://whc.unesco.org/en/tentativelists/5999/)
- [Geoglifo · Wikipédia](https://pt.wikipedia.org/wiki/Geoglifo)

## Licença

Desenvolvimento original por **Ilia Akhmetshin**. Todos os direitos reservados. [Licença e materiais de terceiros](LICENSE).
