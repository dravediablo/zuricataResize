"""
Zuricata Resize — Redimensionado masivo de imágenes para macOS.
Requiere: pip install Pillow
Ejecutar: python3 ZuricataResize.py
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# --- ESTO ES LO QUE FALTA ---
try:
    from tkmacosx import Button as MacButton
except ImportError:
    # Si por algo falla la librería, usamos el botón normal
    MacButton = tk.Button
# ────────────────────────────
from PIL import Image

# ─────────────────────────────────────────────
#  Lógica de procesamiento
# ─────────────────────────────────────────────

SUPPORTED = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.tif')

PRESETS = [
    ("Personalizado",          None),
    ("2000 × 3000  — Retrato estándar",   (2000, 3000)),
    ("3000 × 2000  — Paisaje estándar",   (3000, 2000)),
    ("1080 × 1080  — Instagram cuadrado", (1080, 1080)),
    ("1080 × 1920  — Stories / Reels",    (1080, 1920)),
    ("1920 × 1080  — Full HD Landscape",  (1920, 1080)),
    ("2480 × 3508  — A4 a 300 dpi",       (2480, 3508)),
    ("3508 × 2480  — A4 apaisado 300 dpi",(3508, 2480)),
    ("4096 × 4096  — Cuadrado 4K",        (4096, 4096)),
    ("800 × 600    — Web pequeño",         (800,  600)),
    ("1200 × 628   — Facebook / OG",      (1200,  628)),
]


def resize_with_padding(image: Image.Image, target_size: tuple) -> Image.Image:
    target_w, target_h = target_size
    img_w, img_h = image.size
    ratio = min(target_w / img_w, target_h / img_h)
    new_size = (int(img_w * ratio), int(img_h * ratio))
    image = image.resize(new_size, Image.Resampling.LANCZOS)
    new_img = Image.new("RGB", target_size, (0, 0, 0))
    offset_x = (target_w - new_size[0]) // 2
    offset_y = (target_h - new_size[1]) // 2
    new_img.paste(image, (offset_x, offset_y))
    return new_img


def collect_images(root_dir: str):
    paths = []
    for root, _, files in os.walk(root_dir):
        for f in files:
            if f.lower().endswith(SUPPORTED):
                paths.append(os.path.join(root, f))
    return paths


def process_images(input_root, output_root, target_size, quality,
                   on_progress, on_done, on_error, should_run):
    all_files = collect_images(input_root)
    total = len(all_files)
    if total == 0:
        on_error("No se encontraron imágenes compatibles en la carpeta de origen.")
        return

    ok = fail = 0
    for i, input_path in enumerate(all_files):
        if not should_run():
            return
        rel      = os.path.relpath(os.path.dirname(input_path), input_root)
        dest_dir = os.path.join(output_root, rel)
        os.makedirs(dest_dir, exist_ok=True)
        name_no_ext = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(dest_dir, name_no_ext + ".jpg")
        try:
            with Image.open(input_path) as img:
                img = img.convert("RGB")
                processed = resize_with_padding(img, target_size)
                processed.save(output_path, "JPEG", quality=quality)
            ok += 1
        except Exception:
            fail += 1
        on_progress(i + 1, total, os.path.basename(input_path), ok, fail)

    on_done(ok, fail, total)


# ─────────────────────────────────────────────
#  Interfaz gráfica
# ─────────────────────────────────────────────

FONT_TITLE  = ("Helvetica Neue", 22, "bold")
FONT_SUB    = ("Helvetica Neue", 12)
FONT_LABEL  = ("Helvetica Neue", 13)
FONT_SMALL  = ("Helvetica Neue", 11)
FONT_MONO   = ("Menlo", 11)
FONT_BTN    = ("Helvetica Neue", 13, "bold")

AMBER  = "#D4780A"
GRAY_L = "#F2F2F2"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Zuricata Resize")
        self.resizable(False, False)

        self._running = False

        # Variables
        self.src_var     = tk.StringVar()
        self.dst_var     = tk.StringVar()
        self.width_var   = tk.StringVar(value="2000")
        self.height_var  = tk.StringVar(value="3000")
        self.quality_var = tk.IntVar(value=90)
        self.preset_var  = tk.StringVar(value=PRESETS[1][0])   # default: 2000×3000

        self._build_ui()
        self._apply_preset()   # sincroniza campos con preset inicial
        self.update_idletasks()
        self.minsize(660, 500)
        self._center()

    # ─── BUILD ──────────────────────────────────────────────

    def _build_ui(self):
        root_pad = dict(padx=28)

        # ══ CABECERA ══════════════════════════════════════
        hdr = tk.Frame(self, bg="white")
        hdr.pack(fill="x")

        inner_hdr = tk.Frame(hdr, bg="white")
        inner_hdr.pack(fill="x", padx=28, pady=(24, 18))

        tk.Label(inner_hdr, text="Zuricata Resize",
                 font=FONT_TITLE, bg="white", fg="#1A1A1A").pack(anchor="w")
        tk.Label(inner_hdr, text="Redimensionado masivo con relleno negro · preserva relación de aspecto",
                 font=FONT_SMALL, bg="white", fg="#888888").pack(anchor="w", pady=(2, 0))

        ttk.Separator(self, orient="horizontal").pack(fill="x")

        # ══ CARPETAS ══════════════════════════════════════
        self._section_label("CARPETAS")
        self._folder_row("Origen",  self.src_var, self._pick_src)
        self._folder_row("Destino", self.dst_var, self._pick_dst)

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=28, pady=(16, 0))

        # ══ RESOLUCIÓN ════════════════════════════════════
        self._section_label("RESOLUCIÓN DE SALIDA")

        # Dropdown presets
        preset_frame = tk.Frame(self, bg="white")
        preset_frame.pack(fill="x", padx=28, pady=(0, 10))

        tk.Label(preset_frame, text="Preset:", font=FONT_LABEL,
                 bg="white", fg="#333", width=9, anchor="w").pack(side="left")

        preset_names = [p[0] for p in PRESETS]
        self.preset_cb = ttk.Combobox(preset_frame, textvariable=self.preset_var,
                                      values=preset_names, state="readonly",
                                      font=FONT_LABEL, width=34)
        self.preset_cb.pack(side="left")
        self.preset_cb.bind("<<ComboboxSelected>>", lambda e: self._apply_preset())

        # Campos manuales (ancho × alto)
        dim_frame = tk.Frame(self, bg="white")
        dim_frame.pack(fill="x", padx=28, pady=(0, 4))

        tk.Label(dim_frame, text="Tamaño:", font=FONT_LABEL,
                 bg="white", fg="#333", width=9, anchor="w").pack(side="left")

        vcmd = (self.register(lambda s: s.isdigit() or s == ""), "%P")

        self.w_entry = tk.Entry(dim_frame, textvariable=self.width_var,
                                font=FONT_MONO, width=7, justify="center",
                                validate="key", validatecommand=vcmd)
        self.w_entry.pack(side="left", ipady=4)
        self.w_entry.bind("<FocusOut>", lambda e: self._on_manual_dim())

        tk.Label(dim_frame, text=" × ", font=FONT_LABEL,
                 bg="white", fg="#555").pack(side="left")

        self.h_entry = tk.Entry(dim_frame, textvariable=self.height_var,
                                font=FONT_MONO, width=7, justify="center",
                                validate="key", validatecommand=vcmd)
        self.h_entry.pack(side="left", ipady=4)
        self.h_entry.bind("<FocusOut>", lambda e: self._on_manual_dim())

        tk.Label(dim_frame, text=" px", font=FONT_SMALL,
                 bg="white", fg="#888").pack(side="left")

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=28, pady=(16, 0))

        # ══ CALIDAD JPEG ══════════════════════════════════
        self._section_label("CALIDAD JPEG")

        q_frame = tk.Frame(self, bg="white")
        q_frame.pack(fill="x", padx=28, pady=(0, 4))

        self.q_label = tk.Label(q_frame, text="90%", font=("Helvetica Neue", 13, "bold"),
                                bg="white", fg=AMBER, width=5, anchor="w")
        self.q_label.pack(side="left")

        self.slider = ttk.Scale(q_frame, from_=50, to=100, orient="horizontal",
                                variable=self.quality_var, length=300,
                                command=self._update_q_label)
        self.slider.pack(side="left", padx=(4, 0))

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=28, pady=(16, 0))

        # ══ PROGRESO ══════════════════════════════════════
        self._section_label("PROGRESO")

        self.status_var = tk.StringVar(value="Esperando…")
        tk.Label(self, textvariable=self.status_var, font=FONT_SMALL,
                 bg="white", fg="#666", anchor="w").pack(fill="x", padx=28)

        # Barra de progreso nativa
        self.progress = ttk.Progressbar(self, orient="horizontal",
                                        mode="determinate", length=500)
        self.progress.pack(fill="x", padx=28, pady=(6, 4))

        # Contadores
        stats = tk.Frame(self, bg="white")
        stats.pack(fill="x", padx=28, pady=(0, 4))
        self.ok_var   = tk.StringVar(value="✓  0  procesadas")
        self.fail_var = tk.StringVar(value="✗  0  errores")
        tk.Label(stats, textvariable=self.ok_var, font=FONT_SMALL,
                 bg="white", fg="#2e7d32").pack(side="left", padx=(0, 20))
        tk.Label(stats, textvariable=self.fail_var, font=FONT_SMALL,
                 bg="white", fg="#c62828").pack(side="left")

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=28, pady=(12, 0))

        # ══ BOTONES ═══════════════════════════════════════
        btn_frame = tk.Frame(self, bg="white")
        btn_frame.pack(fill="x", padx=28, pady=20)

        inner_btns = tk.Frame(btn_frame, bg="white")
        inner_btns.pack(side="left")

        # CHANGED: Using MacButton for the Process button
        self.run_btn = MacButton(
            inner_btns, text="▶   PROCESAR IMÁGENES",
            font=FONT_BTN, bg=AMBER, fg="white",
            activebackground="#B5660A", activeforeground="white",
            borderless=1, focuscolor='', # Removes the blue focus ring
            padx=22, pady=10,
            cursor="pointinghand", command=self._start)
        self.run_btn.pack(side="left")

        # CHANGED: Using MacButton for the Cancel button
        self.stop_btn = MacButton(
            inner_btns, text="◼  Cancelar",
            font=("Helvetica Neue", 13), bg=GRAY_L, fg="#555",
            activebackground="#DCDCDC", activeforeground="#333",
            borderless=1,
            padx=18, pady=10,
            cursor="pointinghand", state="disabled", command=self._cancel)
        self.stop_btn.pack(side="left", padx=(12, 0))

        self.configure(bg="white")

    # ─── HELPERS UI ─────────────────────────────────────────

    def _section_label(self, text):
        tk.Label(self, text=text, font=("Helvetica Neue", 9, "bold"),
                 bg="white", fg="#AAAAAA").pack(anchor="w", padx=28, pady=(14, 4))

    def _folder_row(self, label, var, cmd):
        row = tk.Frame(self, bg="white")
        row.pack(fill="x", padx=28, pady=(0, 8))

        tk.Label(row, text=f"{label}:", font=FONT_LABEL, bg="white",
                 fg="#333", width=9, anchor="w").pack(side="left")

        # CHANGED: Using MacButton to allow color rendering
        MacButton(row, text="Elegir...", font=FONT_SMALL,
                  bg=GRAY_L, fg=AMBER, activebackground="#E8E8E8",
                  activeforeground=AMBER, borderless=1, # borderless makes it look cleaner
                  padx=10, pady=6, cursor="pointinghand",
                  command=cmd).pack(side="right")

        entry = tk.Entry(row, textvariable=var, font=FONT_SMALL,
                         bg=GRAY_L, fg="#1A1A1A", relief="flat",
                         highlightthickness=1, highlightbackground="#CCCCCC",
                         highlightcolor=AMBER, state="readonly",
                         readonlybackground=GRAY_L)
        entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.geometry(f"+{x}+{y}")

    # ─── PRESET LOGIC ───────────────────────────────────────

    def _apply_preset(self):
        name = self.preset_var.get()
        for label, size in PRESETS:
            if label == name:
                if size is not None:
                    self.width_var.set(str(size[0]))
                    self.height_var.set(str(size[1]))
                    self.w_entry.config(state="disabled", disabledbackground="#EFEFEF",
                                        disabledforeground="#888")
                    self.h_entry.config(state="disabled", disabledbackground="#EFEFEF",
                                        disabledforeground="#888")
                else:
                    self.w_entry.config(state="normal", bg=GRAY_L, fg="#1A1A1A")
                    self.h_entry.config(state="normal", bg=GRAY_L, fg="#1A1A1A")
                break

    def _on_manual_dim(self):
        # Si el usuario edita los campos manualmente → cambiar dropdown a "Personalizado"
        self.preset_var.set("Personalizado")
        self._apply_preset()

    def _update_q_label(self, val=None):
        self.q_label.config(text=f"{int(float(self.quality_var.get()))}%")

    # ─── CARPETAS ───────────────────────────────────────────

    def _pick_src(self):
        d = filedialog.askdirectory(title="Carpeta de origen")
        if d:
            self.src_var.set(d)

    def _pick_dst(self):
        d = filedialog.askdirectory(title="Carpeta de destino")
        if d:
            self.dst_var.set(d)

    # ─── VALIDACIÓN ─────────────────────────────────────────

    def _validate(self):
        src = self.src_var.get().strip()
        dst = self.dst_var.get().strip()
        if not src or not os.path.isdir(src):
            messagebox.showerror("Error", "Elige una carpeta de origen válida.")
            return None
        if not dst:
            messagebox.showerror("Error", "Elige una carpeta de destino.")
            return None
        try:
            w = int(self.width_var.get())
            h = int(self.height_var.get())
            assert w > 0 and h > 0
        except Exception:
            messagebox.showerror("Error", "El ancho y alto deben ser números enteros positivos.")
            return None
        if src == dst:
            if not messagebox.askyesno("Atención",
                    "Origen y destino son la misma carpeta.\n¿Continuar de todas formas?"):
                return None
        return src, dst, (w, h)

    # ─── PROCESO ────────────────────────────────────────────

    def _start(self):
        params = self._validate()
        if not params:
            return
        src, dst, size = params
        quality = int(self.quality_var.get())

        self._running = True
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.ok_var.set("✓  0  procesadas")
        self.fail_var.set("✗  0  errores")
        self.status_var.set("Iniciando…")
        self.progress["value"] = 0

        threading.Thread(
            target=process_images,
            args=(src, dst, size, quality,
                  self._on_progress, self._on_done, self._on_err,
                  lambda: self._running),
            daemon=True
        ).start()

    def _cancel(self):
        self._running = False
        self.status_var.set("Cancelado por el usuario.")
        self._reset_buttons()

    # ─── CALLBACKS (hilo → UI) ──────────────────────────────

    def _on_progress(self, current, total, filename, ok, fail):
        if not self._running:
            return
        pct = (current / total) * 100
        self.after(0, lambda: self._update_ui(pct, filename, current, total, ok, fail))

    def _update_ui(self, pct, filename, current, total, ok, fail):
        self.progress["value"] = pct
        short = filename if len(filename) <= 45 else "…" + filename[-43:]
        self.status_var.set(f"[{current} / {total}]   {short}")
        self.ok_var.set(f"✓  {ok}  procesadas")
        self.fail_var.set(f"✗  {fail}  errores")

    def _on_done(self, ok, fail, total):
        self._running = False
        def _finish():
            self.progress["value"] = 100
            self.status_var.set(f"¡Listo! — {total} imágenes revisadas.")
            self.ok_var.set(f"✓  {ok}  procesadas")
            self.fail_var.set(f"✗  {fail}  errores")
            self._reset_buttons()
            messagebox.showinfo("Proceso completado",
                                f"Total revisadas:  {total}\n"
                                f"✓ Exitosas:       {ok}\n"
                                f"✗ Con errores:    {fail}")
        self.after(0, _finish)

    def _on_err(self, msg):
        self._running = False
        self.after(0, lambda: (
            messagebox.showerror("Error", msg),
            self._reset_buttons()
        ))

    def _reset_buttons(self):
        self.run_btn.config(state="normal")
        self.stop_btn.config(state="disabled")


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app = App()
    app.mainloop()
