# Geoglifos do Acre

[English](README.md) · [Русский](README.ru.md) · **Português (Brasil)**

[**Site do projeto e atlas de imagens de satélite**](https://acre.foxrend.com/)

Aplicativo para traçar possíveis vestígios de estruturas de terra em imagens de satélite. O projeto parte de um exemplo do Acre, onde povos indígenas do período pré-colonial construíram recintos geométricos com valas e aterros. Alguns recintos são ligados por caminhos. [Lista Indicativa da UNESCO](https://whc.unesco.org/en/tentativelists/5999/) · [Watling et al., PNAS (2017)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5338430/)

## Da imagem de satélite à máscara

| Imagem de entrada | Contornos traçados |
| --- | --- |
| ![Imagem de satélite com vestígios geométricos pouco visíveis](docs/images/detection-input.webp) | ![Contornos concêntricos em ciano e trecho parcial em magenta na mesma imagem](docs/images/detection-overlay.webp) |

O exemplo mostra uma estrutura quase quadrada com contornos internos e um trecho inclinado e incompleto mais abaixo, à direita. A mesma [segmentação está disponível no site](https://acre.foxrend.com/#method).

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

O aplicativo usa Python, OpenCV, NumPy, SciPy e Tkinter. Estradas, limites de parcelas e vegetação podem gerar sinais semelhantes, por isso os traços precisam de revisão antes de qualquer interpretação arqueológica. A máscara usa as coordenadas de pixel da imagem.

## Referências

- [James Q. Jacobs · Imagens e acervo de geoglifos da Amazônia](https://www.jqjacobs.net/archaeology/geoglyph.html)
- [Walker et al., PeerJ (2023) · Previsão da localização de sítios arqueológicos com aprendizado de máquina](https://pmc.ncbi.nlm.nih.gov/articles/PMC10069417/)
