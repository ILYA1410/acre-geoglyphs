"""Interface text in English, Russian, and Brazilian Portuguese."""

LANGUAGES = {"en": "English", "ru": "Русский", "pt-BR": "Português (Brasil)"}

# Each row follows the order of LANGUAGES.
TEXT = {
    "title": ("Geoglyph Tracer", "Трассировщик геоглифов", "Traçador de geoglifos"),
    "file": ("File", "Файл", "Arquivo"),
    "edit": ("Edit", "Правка", "Editar"),
    "processing": ("Processing", "Обработка", "Processamento"),
    "view": ("View", "Вид", "Exibir"),
    "language": ("Language", "Язык", "Idioma"),
    "help": ("Help", "Справка", "Ajuda"),
    "controls": ("Controls", "Управление", "Controles"),
    "open_image": ("Open image…", "Открыть снимок…", "Abrir imagem…"),
    "paste_image": ("Paste image", "Вставить снимок", "Colar imagem"),
    "open_sample": ("Open Acre sample", "Открыть пример Acre", "Abrir exemplo do Acre"),
    "save_mask": ("Save binary mask…", "Сохранить бинарную маску…", "Salvar máscara binária…"),
    "save_overlay": ("Save color overlay…", "Сохранить цветное наложение…", "Salvar sobreposição colorida…"),
    "exit": ("Exit", "Выход", "Sair"),
    "undo": ("Undo", "Отменить", "Desfazer"),
    "redo": ("Redo", "Повторить", "Refazer"),
    "clear": ("Clear overlay", "Очистить разметку", "Limpar marcações"),
    "detect_image": ("Process image", "Обработать снимок", "Processar imagem"),
    "general_search": ("Search the entire image", "Общий поиск по кадру", "Buscar na imagem inteira"),
    "fit_window": ("Fit to window", "Вписать в окно", "Ajustar à janela"),
    "actual_size": ("Zoom to 100%", "Масштаб 100%", "Zoom de 100%"),
    "show_overlay": ("Show overlay", "Показывать разметку", "Exibir marcações"),
    "open": ("Open", "Открыть", "Abrir"),
    "paste": ("Paste", "Вставить", "Colar"),
    "sample": ("Sample", "Пример", "Exemplo"),
    "detect": ("Detect", "Детекция", "Detectar"),
    "png_mask": ("PNG Mask", "Маска PNG", "Máscara PNG"),
    "fit": ("Fit", "Вписать", "Ajustar"),
    "overlay": ("Overlay", "Разметка", "Marcações"),
    "tool": ("Tool", "Инструмент", "Ferramenta"),
    "trace": ("Trace", "Трасса", "Traçar"),
    "eraser": ("Eraser", "Ластик", "Borracha"),
    "pan": ("Pan", "Перемещение", "Mover imagem"),
    "size": ("Size in pixels", "Размер в пикселях", "Tamanho em pixels"),
    "stroke": ("Stroke", "Штрих", "Espessura do traço"),
    "capture": ("Snap radius", "Захват линии", "Raio de captura"),
    "structure_color": ("Structure color", "Цвет структуры", "Cor da estrutura"),
    "cyan": ("Cyan", "Бирюзовая", "Ciano"),
    "magenta": ("Magenta", "Пурпурная", "Magenta"),
    "structure": ("Structure {number}", "Структура {number}", "Estrutura {number}"),
    "images": ("Images", "Изображения", "Imagens"),
    "all_files": ("All files", "Все файлы", "Todos os arquivos"),
    "clipboard": ("Clipboard", "Буфер обмена", "Área de transferência"),
    "ready": ("Open an image, drop a file here, or paste from the clipboard.",
              "Откройте снимок, перетащите файл или вставьте изображение из буфера.",
              "Abra uma imagem, arraste um arquivo ou cole da área de transferência."),
    "drop_hint": ("Drop an image here\nCtrl+V to paste", "Перетащите снимок сюда\nCtrl+V — вставить изображение",
                  "Arraste uma imagem para cá\nCtrl+V para colar"),
    "clipboard_empty": ("The clipboard contains no image or file.", "В буфере нет изображения или файла.",
                        "A área de transferência não contém imagem nem arquivo."),
    "too_small": ("The image is too small.", "Слишком маленькое изображение.", "A imagem é muito pequena."),
    "processing_image": ("Processing image…", "Обработка снимка…", "Processando imagem…"),
    "wait": ("Wait for processing to finish.", "Дождитесь завершения обработки.", "Aguarde o fim do processamento."),
    "processing_error": ("Processing failed. {error}", "Ошибка обработки. {error}", "Falha no processamento. {error}"),
    "reference_match": ("Reference image matched", "Совпадение с эталонным снимком", "Imagem de referência reconhecida"),
    "paired_search": ("Paired contour search", "Поиск парных контуров", "Busca de contornos em pares"),
    "result": ("{method} · Structures: {count}", "{method} · Структур: {count}", "{method} · Estruturas: {count}"),
    "no_results": ("No paired contours found. You can trace lines manually.",
                   "Парных контуров не найдено. Можно провести трассу вручную.",
                   "Nenhum contorno em par encontrado. Você pode traçar as linhas manualmente."),
    "saved": ("Saved: {name}", "Сохранено: {name}", "Salvo: {name}"),
    "open_error": ("Open image", "Открытие снимка", "Abrir imagem"),
    "paste_error": ("Paste image", "Вставка изображения", "Colar imagem"),
    "save_error": ("Save image", "Сохранение", "Salvar imagem"),
    "trace_hint": ("Click to commit the segment. Right-click or press Esc to finish.",
                   "Клик закрепляет участок. ПКМ или Esc завершает трассу.",
                   "Clique para fixar o trecho. Use o botão direito ou Esc para concluir."),
    "help_text": (
        "Processing starts automatically when you open an image.\n\n"
        "Trace: click on a line to set an anchor, then move the pointer to preview the path. "
        "Click again to commit the segment. Right-click or press Esc to finish. "
        "Place anchors closer together on tight bends.\n\n"
        "Eraser: hold the left mouse button and drag over the markings.\n"
        "Use the wheel to zoom and the middle mouse button to pan.\n"
        "Save your edits before running detection again. Ctrl+Z restores the previous result.",
        "После открытия снимок обрабатывается автоматически.\n\n"
        "Трасса: поставьте опорную точку на линии и двигайте мышь, чтобы увидеть предлагаемый путь. "
        "Повторный клик закрепляет участок. ПКМ или Esc завершает трассу. "
        "На крутых поворотах ставьте опоры чаще.\n\n"
        "Ластик: зажмите левую кнопку и проведите по разметке.\n"
        "Колесо меняет масштаб. Средняя кнопка перемещает снимок.\n"
        "Перед повторной детекцией сохраните разметку. Ctrl+Z возвращает предыдущий вариант.",
        "O processamento começa automaticamente ao abrir uma imagem.\n\n"
        "Traçar: clique na linha para marcar um ponto de apoio e mova o cursor para ver o caminho sugerido. "
        "Clique novamente para fixar o trecho. Use o botão direito ou Esc para concluir. "
        "Em curvas fechadas, aproxime os pontos de apoio.\n\n"
        "Borracha: mantenha o botão esquerdo pressionado e arraste sobre as marcações.\n"
        "Use a roda do mouse para ajustar o zoom e o botão do meio para mover a imagem.\n"
        "Salve as alterações antes de repetir a detecção. Ctrl+Z restaura o resultado anterior.",
    ),
}

LANGUAGE_INDEX = {language: index for index, language in enumerate(LANGUAGES)}


def translate(language, key, **values):
    return TEXT[key][LANGUAGE_INDEX[language]].format(**values)
