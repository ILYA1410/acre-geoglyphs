"""Classic Windows editor for automatic and cursor-guided line masks."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
import zlib

import numpy as np
from PIL import Image, ImageGrab, ImageTk, ImageOps
from tkinterdnd2 import DND_FILES, TkinterDnD

from translations import LANGUAGES, translate
from vision import COLORS, ROOT, detail, detect, magnetic_path, stroke


IMAGE_EXTENSIONS = "*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp"
PALETTE = np.uint8([(0, 0, 0), *COLORS])


def read_image(path):
    with Image.open(path) as image:
        return np.asarray(ImageOps.exif_transpose(image).convert("RGB")).copy()


def compose(rgb, labels, opacity=.72):
    out = rgb.copy()
    occupied = labels > 0
    out[occupied] = np.rint(rgb[occupied]*(1-opacity) + PALETTE[labels[occupied]]*opacity)
    return out


class Editor:
    def __init__(self, root):
        self.root = root
        self.language = tk.StringVar(master=root, value="en")
        self.menu = None
        self.localized_widgets = []
        root.iconbitmap(str(ROOT / "compass.ico"))
        root.geometry("1230x850")
        root.minsize(800, 660)
        root.option_add("*Font", "Tahoma 9")
        self.rgb = self.labels = self.band = None
        self.path = None
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.revision = 0
        self.undo_stack, self.redo_stack = [], []
        self.handle = None
        self.zoom = 1.
        self.origin = np.zeros(2)
        self.fit_view = True
        self.last = self.anchor = self.pan_start = None
        self.cursor = None
        self.render_task = None
        self.trace_task = None
        self.tool = tk.StringVar(value="trace")
        self.overlay = tk.BooleanVar(value=True)
        self.layer = tk.IntVar(value=1)
        self.eraser = tk.IntVar(value=26)
        self.width = tk.IntVar(value=5)
        self.radius = tk.IntVar(value=18)
        self.status = tk.StringVar()
        self.coords = tk.StringVar(value="")
        self.set_status("ready")
        self.update_title()
        self.make_ui()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def tr(self, key, **values):
        return translate(self.language.get(), key, **values)

    def set_status(self, key, **values):
        self.status_message = key, values
        self.update_status()

    def update_status(self):
        key, values = self.status_message
        if key == "result":
            values = {**values, "method": self.tr(values["method"])}
        self.status.set(self.tr(key, **values))

    def update_title(self):
        title = self.tr("title")
        if self.rgb is not None:
            image_name = self.path.name if self.path else self.tr("clipboard")
            title = f"{image_name} — {title}"
        self.root.title(title)

    def localized(self, widget, key, **values):
        widget.configure(text=self.tr(key, **values))
        self.localized_widgets.append((widget, key, values))
        return widget

    def change_language(self):
        self.make_menu()
        for widget, key, values in self.localized_widgets:
            widget.configure(text=self.tr(key, **values))
        self.update_title()
        self.update_status()
        self.schedule_render()

    def make_menu(self):
        root = self.root
        t = self.tr
        menus = tk.Menu(root, tearoff=False)
        root.config(menu=menus)
        if self.menu is not None:
            self.menu.destroy()
        self.menu = menus
        filemenu = tk.Menu(menus, tearoff=False)
        menus.add_cascade(label=t("file"), menu=filemenu)
        filemenu.add_command(label=t("open_image"), accelerator="Ctrl+O", command=self.open_dialog)
        filemenu.add_command(label=t("paste_image"), accelerator="Ctrl+V", command=self.paste)
        filemenu.add_command(label=t("open_sample"), command=self.demo)
        filemenu.add_separator()
        filemenu.add_command(label=t("save_mask"), accelerator="Ctrl+S", command=self.save_mask)
        filemenu.add_command(label=t("save_overlay"), command=self.save_overlay)
        filemenu.add_separator()
        filemenu.add_command(label=t("exit"), command=self.close)
        edit = tk.Menu(menus, tearoff=False)
        menus.add_cascade(label=t("edit"), menu=edit)
        edit.add_command(label=t("undo"), accelerator="Ctrl+Z", command=self.undo)
        edit.add_command(label=t("redo"), accelerator="Ctrl+Y", command=self.redo)
        edit.add_command(label=t("clear"), command=self.clear)
        detection = tk.Menu(menus, tearoff=False)
        menus.add_cascade(label=t("processing"), menu=detection)
        detection.add_command(label=t("detect_image"), accelerator="F5", command=self.run_detection)
        detection.add_command(label=t("general_search"), command=lambda: self.run_detection("general"))
        view = tk.Menu(menus, tearoff=False)
        menus.add_cascade(label=t("view"), menu=view)
        view.add_command(label=t("fit_window"), command=self.fit)
        view.add_command(label=t("actual_size"), command=self.one_to_one)
        view.add_checkbutton(label=t("show_overlay"), variable=self.overlay, command=self.invalidate)
        language = tk.Menu(menus, tearoff=False)
        menus.add_cascade(label=t("language"), menu=language)
        for code, name in LANGUAGES.items():
            language.add_radiobutton(label=name, value=code, variable=self.language,
                                     command=self.change_language)
        help_menu = tk.Menu(menus, tearoff=False)
        menus.add_cascade(label=t("help"), menu=help_menu)
        help_menu.add_command(label=t("controls"), command=self.help)

    def make_ui(self):
        root = self.root
        self.make_menu()
        toolbar = tk.Frame(root, bd=1, relief="raised", padx=4, pady=4)
        toolbar.pack(fill="x")
        for key, action in [("open", self.open_dialog), ("paste", self.paste),
                            ("sample", self.demo), ("detect", self.run_detection),
                            ("undo", self.undo), ("png_mask", self.save_mask), ("fit", self.fit)]:
            self.localized(tk.Button(toolbar, command=action, padx=7), key).pack(side="left", padx=2)
        tk.Button(toolbar, text="100%", command=self.one_to_one, padx=7).pack(side="left", padx=2)
        self.localized(tk.Checkbutton(toolbar, variable=self.overlay, command=self.invalidate),
                       "overlay").pack(side="right")

        status = tk.Frame(root, bd=1, relief="sunken")
        status.pack(side="bottom", fill="x")
        tk.Label(status, textvariable=self.status, anchor="w", padx=6).pack(side="left", fill="x", expand=True)
        tk.Label(status, textvariable=self.coords, width=27, anchor="e", padx=6).pack(side="right")

        side = tk.Frame(root, bd=2, relief="groove", padx=8, pady=7, width=194)
        side.pack(side="left", fill="y")
        tools = self.localized(tk.LabelFrame(side, padx=5, pady=5), "tool")
        tools.pack(fill="x", pady=(0, 8))
        for key in ("trace", "eraser", "pan"):
            radio = tk.Radiobutton(tools, value=key, variable=self.tool, command=self.end_trace)
            self.localized(radio, key).pack(anchor="w")
        settings = self.localized(tk.LabelFrame(side, padx=5, pady=5), "size")
        settings.pack(fill="x", pady=(0, 8))
        for key, value, low, high in [("eraser", self.eraser, 2, 150),
                                     ("stroke", self.width, 1, 30),
                                     ("capture", self.radius, 3, 64)]:
            self.localized(tk.Label(settings), key).pack(anchor="w")
            tk.Scale(settings, from_=low, to=high, orient="horizontal",
                     variable=value, length=150).pack(fill="x")
        colors = self.localized(tk.LabelFrame(side, padx=5, pady=5), "structure_color")
        colors.pack(fill="x")
        for i, rgb in enumerate(COLORS, 1):
            key = {1: "cyan", 2: "magenta"}.get(i, "structure")
            color = "#%02x%02x%02x" % rgb
            radio = tk.Radiobutton(colors, value=i, variable=self.layer,
                                   selectcolor=color, command=self.end_trace)
            self.localized(radio, key, number=i).pack(anchor="w")
        self.canvas = tk.Canvas(root, bg="#292929", bd=2, relief="sunken", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.drop_target_register(DND_FILES)
        self.canvas.dnd_bind("<<Drop>>", self.drop)
        self.canvas.bind("<Configure>", lambda e: self.fit() if self.fit_view else self.schedule_render())
        self.canvas.bind("<Motion>", self.motion)
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Button-3>", lambda e: self.end_trace())
        self.canvas.bind("<ButtonPress-2>", self.pan_begin)
        self.canvas.bind("<B2-Motion>", self.pan)
        self.canvas.bind("<ButtonRelease-2>", self.release)
        self.canvas.bind("<MouseWheel>", self.wheel)
        for key, action in [("<Control-o>",self.open_dialog), ("<Control-v>",self.paste),
                            ("<Control-s>",self.save_mask), ("<Control-z>",self.undo),
                            ("<Control-y>",self.redo), ("<F5>",self.run_detection),
                            ("<Escape>",self.end_trace)]:
            root.bind(key, lambda event, act=action: (act(), "break")[1])
        self.schedule_render()

    def help(self):
        messagebox.showinfo(self.tr("controls"), self.tr("help_text"), parent=self.root)

    def close(self):
        self.worker.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def open_dialog(self):
        formats = [(self.tr("images"), IMAGE_EXTENSIONS), (self.tr("all_files"), "*.*")]
        name = filedialog.askopenfilename(title=self.tr("open_error"), filetypes=formats, parent=self.root)
        if name:
            self.open_file(name)

    def open_file(self, name):
        try:
            self.load(read_image(name), Path(name))
        except (OSError, ValueError) as exc:
            messagebox.showerror(self.tr("open_error"), str(exc), parent=self.root)

    def demo(self):
        self.open_file(ROOT/"reference.png")

    def drop(self, event):
        for name in self.root.tk.splitlist(event.data):
            if Path(name).is_file():
                self.open_file(name)
                break
        return "copy"

    def paste(self):
        try:
            item = ImageGrab.grabclipboard()
            if isinstance(item, Image.Image):
                self.load(np.asarray(item.convert("RGB")).copy(), None)
            elif isinstance(item, list) and item:
                self.open_file(item[0])
            else:
                self.set_status("clipboard_empty")
        except (OSError, ValueError) as exc:
            messagebox.showerror(self.tr("paste_error"), str(exc), parent=self.root)

    def load(self, rgb, path):
        if min(rgb.shape[:2]) < 8:
            raise ValueError(self.tr("too_small"))
        self.end_trace()
        self.last = self.pan_start = self.cursor = None
        self.rgb, self.path = rgb, path
        self.labels = np.zeros(rgb.shape[:2], np.uint8)
        self.band = None
        self.revision += 1
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.update_title()
        self.overlay.set(True)
        self.invalidate()
        self.fit()
        self.run_detection()

    def run_detection(self, mode="auto"):
        if self.rgb is None:
            return
        self.end_trace()
        self.last = None
        if self.job is not None:
            self.job.cancel()
        version, rgb = self.revision, self.rgb
        self.set_status("processing_image")
        task = self.worker.submit(detect, rgb, mode)
        self.job = task

        def check():
            if task is not self.job:
                return
            if not task.done():
                self.root.after(60, check)
                return
            self.job = None
            if self.revision != version:
                return
            try:
                labels, method = task.result()
            except Exception as exc:
                self.set_status("processing_error", error=exc)
                return
            self.remember()
            self.labels = labels
            count = len(np.unique(labels[labels > 0]))
            if count:
                self.set_status("result", method=method, count=count)
            else:
                self.set_status("no_results")
            self.invalidate()

        self.root.after(60, check)

    def lock_edit(self):
        if self.job is None:
            return False
        self.set_status("wait")
        return True

    def snapshot(self):
        return zlib.compress(self.labels.tobytes(), 1)

    def remember(self):
        self.undo_stack.append(self.snapshot())
        del self.undo_stack[:-30]
        self.redo_stack.clear()

    def restore(self, source, target):
        if self.labels is None or self.lock_edit() or not source:
            return
        self.end_trace()
        target.append(self.snapshot())
        self.labels = np.frombuffer(zlib.decompress(source.pop()), dtype=np.uint8).reshape(self.labels.shape).copy()
        self.invalidate()

    def undo(self):
        self.restore(self.undo_stack, self.redo_stack)

    def redo(self):
        self.restore(self.redo_stack, self.undo_stack)

    def clear(self):
        if self.labels is None or self.lock_edit() or not self.labels.any():
            return
        self.end_trace()
        self.remember()
        self.labels.fill(0)
        self.invalidate()

    def export(self, overlay):
        if self.labels is None or self.lock_edit():
            return
        stem = self.path.stem if self.path else "image"
        name = filedialog.asksaveasfilename(parent=self.root, defaultextension=".png",
               title=self.tr("save_error"),
               initialfile=f"{stem}_{'overlay' if overlay else 'mask'}.png",
               filetypes=[("PNG", "*.png")])
        if not name:
            return
        try:
            data = compose(self.rgb, self.labels) if overlay else (self.labels > 0).astype(np.uint8)*255
            Image.fromarray(data).save(name, format="PNG")
            self.set_status("saved", name=Path(name).name)
        except OSError as exc:
            messagebox.showerror(self.tr("save_error"), str(exc), parent=self.root)

    def save_mask(self):
        self.export(False)

    def save_overlay(self):
        self.export(True)

    def invalidate(self):
        self.schedule_render()

    def schedule_render(self):
        if self.render_task is None:
            self.render_task = self.root.after_idle(self.render)

    def canvas_size(self):
        return np.array([self.canvas.winfo_width(), self.canvas.winfo_height()])

    def fit(self):
        if self.rgb is None:
            return
        size = self.canvas_size()
        extent = np.array(self.rgb.shape[1::-1])
        self.zoom = max(.001, min((size-12)/extent))
        self.origin = (size - extent*self.zoom)/2
        self.fit_view = True
        self.schedule_render()

    def one_to_one(self):
        if self.rgb is not None:
            self.zoom = 1.
            self.origin = (self.canvas_size() - self.rgb.shape[1::-1])/2
            self.fit_view = False
            self.schedule_render()

    def wheel(self, event):
        if self.rgb is None:
            return
        pivot = np.array([event.x, event.y])
        before = self.image_point(event)
        self.zoom = float(np.clip(self.zoom*1.21**(event.delta/120), .015, 20))
        self.origin = pivot-before*self.zoom
        self.fit_view = False
        self.schedule_render()

    def render(self):
        self.render_task = None
        canvas = self.canvas
        canvas.delete("image")
        if self.rgb is None:
            canvas.create_text(*(self.canvas_size()/2), fill="#dbdbdb", tags="image",
                               text=self.tr("drop_hint"), justify="center")
            return
        extent = np.array(self.rgb.shape[1::-1])
        lo = np.maximum(0, np.floor(-self.origin/self.zoom)).astype(int)
        hi = np.minimum(extent, np.ceil((self.canvas_size()-self.origin)/self.zoom)).astype(int)
        if np.any(hi <= lo):
            return
        # Compose only the visible crop, including during brush drags.
        region = np.s_[lo[1]:hi[1],lo[0]:hi[0]]
        rgb = self.rgb[region]
        frame = compose(rgb, self.labels[region]) if self.overlay.get() else rgb
        size = tuple(np.maximum(1, np.rint((hi-lo)*self.zoom).astype(int)))
        method = Image.Resampling.BILINEAR if self.zoom < 1 else Image.Resampling.NEAREST
        self.handle = ImageTk.PhotoImage(Image.fromarray(frame).resize(size, method), master=self.root)
        canvas.create_image(*(self.origin+lo*self.zoom), image=self.handle, anchor="nw", tags="image")
        canvas.tag_lower("image")
        self.draw_cursor()

    def image_point(self, event):
        return (np.array([event.x,event.y]) - self.origin)/self.zoom

    def in_image(self, point):
        return self.rgb is not None and np.all(point >= 0) and np.all(point < self.rgb.shape[1::-1])

    def draw_cursor(self):
        self.canvas.delete("cursor")
        if self.cursor is None or self.rgb is None:
            return
        if self.tool.get() == "eraser" and self.in_image(self.cursor):
            x,y = self.origin + self.cursor*self.zoom
            r = max(2, self.eraser.get()*self.zoom/2)
            self.canvas.create_oval(x-r,y-r,x+r,y+r,outline="white",tags="cursor")
        if self.anchor is not None:
            if self.trace_task is None:
                self.trace_task = self.root.after(30, self.preview_trace)

    def motion(self, event):
        if self.rgb is None:
            return
        p = self.image_point(event)
        self.cursor = p
        self.coords.set(f"{int(p[0])}, {int(p[1])}   |   {self.zoom:.0%}" if self.in_image(p)
                        else f"{self.zoom:.0%}")
        self.draw_cursor()

    def preview_trace(self):
        self.trace_task = None
        self.canvas.delete("trace")
        if self.anchor is None or self.cursor is None:
            return
        a = self.origin + self.anchor*self.zoom
        self.canvas.create_rectangle(*a-3, *a+3, outline="white", tags="trace")
        if self.in_image(self.cursor):
            points = magnetic_path(self.band, self.anchor, self.cursor, self.radius.get())
            line = (self.origin + points*self.zoom).ravel().tolist()
            self.canvas.create_line(*line, fill="#%02x%02x%02x" % COLORS[self.layer.get()-1],
                                    width=2, dash=(5, 3), tags="trace")

    def end_trace(self):
        self.anchor = None
        if self.trace_task is not None:
            self.root.after_cancel(self.trace_task)
            self.trace_task = None
        self.canvas.delete("trace")

    def press(self, event):
        if self.rgb is None:
            return
        tool = self.tool.get()
        if tool == "pan":
            self.pan_begin(event)
            return
        self.cursor = p = self.image_point(event)
        if not self.in_image(p) or self.lock_edit():
            return
        if tool == "eraser":
            self.remember()
            self.last = p
            stroke(self.labels, [p], 0, self.eraser.get())
            self.invalidate()
            return
        if self.anchor is None:
            if self.band is None:
                self.band = detail(self.rgb)
            self.anchor = p
            self.set_status("trace_hint")
        else:
            points = magnetic_path(self.band, self.anchor, p, self.radius.get())
            self.remember()
            stroke(self.labels, points, self.layer.get(), self.width.get())
            self.anchor = points[-1]
            self.invalidate()
        self.preview_trace()

    def drag(self, event):
        if self.pan_start is not None:
            self.pan(event)
        elif self.last is not None:
            self.cursor = p = self.image_point(event)
            stroke(self.labels, [self.last, p], 0, self.eraser.get())
            self.last = p
            self.invalidate()

    def release(self, event):
        self.last = self.pan_start = None

    def pan_begin(self, event):
        if self.rgb is not None:
            self.pan_start = np.array([event.x,event.y]) - self.origin

    def pan(self, event):
        if self.pan_start is not None:
            self.origin = np.array([event.x,event.y]) - self.pan_start
            self.fit_view = False
            self.schedule_render()


if __name__ == "__main__":
    import sys
    window = TkinterDnD.Tk()
    editor = Editor(window)
    if len(sys.argv) > 1:
        window.after_idle(lambda: editor.open_file(sys.argv[1]))
    window.mainloop()
