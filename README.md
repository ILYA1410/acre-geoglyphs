# Acre Geoglyphs

**English** · [Русский](README.ru.md) · [Português (Brasil)](README.pt-BR.md)

[**Project website and satellite atlas**](https://acre.foxrend.com/)

A desktop tool for tracing possible earthwork outlines in satellite images. It was developed around an example from Acre, Brazil, where precolonial Indigenous communities built geometric enclosures with ditches and earthen banks. Some enclosures are linked by roads. [UNESCO Tentative List](https://whc.unesco.org/en/tentativelists/5999/) · [Watling et al., PNAS (2017)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5338430/)

## From satellite image to mask

| Input image | Traced outlines |
| --- | --- |
| ![Satellite image with faint geometric traces](docs/images/detection-input.webp) | ![Cyan nested outlines and a magenta partial feature on the same image](docs/images/detection-overlay.webp) |

The example shows an approximately square enclosure with nested outlines and a partial, angled feature farther down and to the right. The site shows the same [segmentation example](https://acre.foxrend.com/#method).

## Run on Windows

Install Python 3.10 or newer with Tcl/Tk, then run `start_geoglyph.bat` from this repository. The launcher installs missing Python dependencies on the first run. Image processing runs locally.

```powershell
python -m pip install -r geoglyph_app/requirements.txt
python geoglyph_app/app.py
```

The app starts in English. Use **Language** to switch to Russian or Brazilian Portuguese.

1. Select **Sample** to open the bundled Acre image, or open, drop or paste your own image. Detection starts automatically.
2. Use **Trace** to snap segments to visible lines or **Eraser** to remove marks. **Ctrl+Z** undoes an edit. Use the mouse wheel to zoom.
3. Use **PNG Mask** to export a binary mask at the size of the original image. The mask uses 0 for the background and 255 for marked traces. The **File** menu also exports a color overlay.

## How detection works

For the bundled Acre scene, the app matches local image features to the reference and refines the known traces using directional filters. For an unfamiliar image, it looks for long, nearly parallel lines and groups them into candidate contours. Use **Processing → Search the entire image** to run that search on the Acre sample as well.

The editor uses Python, OpenCV, NumPy, SciPy and Tkinter. Roads, field boundaries and vegetation can produce similar signals, so inspect the outlines before using them as archaeological evidence. The mask is a pixel raster for the loaded image.

## Further reading

- [James Q. Jacobs · Amazon geoglyph imagery and archive](https://www.jqjacobs.net/archaeology/geoglyph.html)
- [Walker et al., PeerJ (2023) · Predicting archaeological site locations with machine learning](https://pmc.ncbi.nlm.nih.gov/articles/PMC10069417/)
