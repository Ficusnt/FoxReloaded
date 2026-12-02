"""
gui.py â€” Interfaz grÃ¡fica completa para FOX.

Una sola ventana: MainWindow alterna entre vistas (menÃº, editor de datos y
opciones de tabla/porcentaje) sin abrir ventanas separadas.

Flujo:
  MenÃº â†’ DataEditor â†’ TablaOptions  â†’ PDF â†’ reset al menÃº
                    â†’ PercentOptions â†’ PDF â†’ reset al menÃº
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from datetime import datetime
from _save_dialog import SavePDFDialog
from styles import *

def _draw_workflow_ribbon(parent, step):
    """Draws the visual progress indicator: Datos -> Opciones -> PDF"""
    ribbon = tk.Frame(parent, bg=BG)
    ribbon.pack(pady=(20, 0), fill="x")
    
    steps = ["Datos", "Opciones", "PDF"]
    for i, name in enumerate(steps):
        # Color the current step in ACCENT, others in BTN_NEUTRAL
        color = ACCENT if i == step else BTN_NEUTRAL
        
        # Step label
        lbl = tk.Label(ribbon, text=name, font=FONT_BOLD, bg=color, fg=FG_LIGHT, 
                       padx=15, pady=5, relief="flat")
        lbl.pack(side="left", padx=5, expand=True, fill="x")
        
        # Arrow (if not last)
        if i < len(steps) - 1:
            arrow = tk.Label(ribbon, text="➔", font=FONT_BOLD, bg=BG, fg=BTN_NEUTRAL)
            arrow.pack(side="left", padx=5)



def _styled_btn(parent, text, command, color=None, width=18):
    color = color or ACCENT
    btn = tk.Button(
        parent, text=text, command=command,
        bg=color, fg=FG_LIGHT, font=FONT_NORMAL,
        relief="flat", bd=0, padx=12, pady=6,
        cursor="hand2", width=width,
        activebackground=ACCENT_DARK, activeforeground=FG_LIGHT,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=ACCENT_DARK if color == ACCENT else color))
    btn.bind("<Leave>", lambda e: btn.config(bg=color))
    return btn


def _center(win, w, h):
    win.update_idletasks()
    x = (win.winfo_screenwidth()  - w) // 2
    y = (win.winfo_screenheight() - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")


def _open_pdf(path):
    """Open a PDF with the system default viewer (cross-platform)."""
    import subprocess
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


_fox_module = None

def _fox():
    """Import fox module â€” cached after first call."""
    global _fox_module
    if _fox_module is not None:
        return _fox_module
    src = os.path.dirname(os.path.abspath(__file__))
    if src not in sys.path:
        sys.path.insert(0, src)
    import fox
    _fox_module = fox
    return fox


_scraper_module = None

def _import_scraper():
    """Import scraper module — cached after first call."""
    global _scraper_module
    if _scraper_module is not None:
        return _scraper_module
    src = os.path.dirname(os.path.abspath(__file__))
    if src not in sys.path:
        sys.path.insert(0, src)
    import scraper
    _scraper_module = scraper
    return scraper


def _app_version():
    """Resuelve la versión de la app.

    Prioridad: modulo _version (generado por CI desde el tag de git) ->
    archivo VERSION en la raíz -> valor por defecto "2.0".
    """
    try:
        import _version  # generado en build; vive junto a gui.py
        v = getattr(_version, "__version__", "").strip()
        if v:
            return v
    except Exception:
        pass
    try:
        with open(os.path.join(_fox().BASE_PATH, "VERSION"), "r", encoding="utf-8") as f:
            v = f.read().strip()
            if v:
                return v
    except OSError:
        pass
    return "2.0"


# ---------------------------------------------------------------------------
# Credenciales de agendae.com.ar (primera ejecucion)
# ---------------------------------------------------------------------------
def _agendae_cfg_path():
    """Ruta de agendae.cfg segun el BASE_PATH del modulo fox."""
    return os.path.join(_fox().BASE_PATH, "agendae.cfg")


def _prompt_agendae_credentials(parent):
    """Pide al usuario sus credenciales de agendae.com.ar y las guarda
    en agendae.cfg. Devuelve True si se escribio el archivo, False si cancelo."""
    dlg = tk.Toplevel(parent)
    dlg.title("FOX — Primer uso: credenciales de agendae.com.ar")
    dlg.configure(bg=BG)
    dlg.resizable(False, False)
    dlg.transient(parent)
    dlg.grab_set()

    tk.Label(dlg, text="Configuracion del scraper", font=FONT_TITLE,
             bg=BG, fg=FG_DARK).pack(pady=(20, 4))
    tk.Label(dlg, text="No se encontro agendae.cfg. Ingresá tus credenciales de "
                       "agendae.com.ar para poder actualizar las tablas.",
             font=FONT_NORMAL, bg=BG, fg="#555", wraplength=360,
             justify="center").pack(pady=(0, 16), padx=20)

    form = tk.Frame(dlg, bg=BG)
    form.pack(padx=20, pady=(0, 16))

    def _field(label, default=""):
        tk.Label(form, text=label, font=FONT_BOLD, bg=BG, fg=FG_DARK).pack(anchor="w", pady=(8, 2))
        e = tk.Entry(form, font=FONT_NORMAL, width=34, relief="solid", bd=1)
        e.pack(fill="x")
        e.insert(0, default)
        return e

    e_usuario = _field("Usuario")
    e_password = _field("Contraseña")
    e_url = _field("URL del sitio", "https://www.agendae.com.ar/")
    e_usuario.focus_set()

    resultado = {"ok": False}

    def _guardar():
        usuario = e_usuario.get().strip()
        password = e_password.get().strip()
        url = e_url.get().strip() or "https://www.agendae.com.ar/"
        if not usuario or not password:
            messagebox.showwarning("Datos incompletos",
                                   "Ingresá usuario y contraseña.", parent=dlg)
            return
        import configparser
        cfg = configparser.ConfigParser()
        cfg["agendae"] = {"usuario": usuario, "password": password, "url": url}
        try:
            with open(_agendae_cfg_path(), "w", encoding="utf-8") as f:
                cfg.write(f)
            resultado["ok"] = True
        except OSError as exc:
            messagebox.showerror("No se pudo guardar",
                                 f"No se pudo escribir agendae.cfg:\n{exc}", parent=dlg)
            return
        dlg.destroy()

    def _cancelar():
        dlg.destroy()

    bb = tk.Frame(dlg, bg=BG)
    bb.pack(pady=(0, 20))
    _styled_btn(bb, "Guardar y continuar", _guardar, ACCENT, 16).pack(side="left", padx=(0, 8))
    _styled_btn(bb, "Cancelar", _cancelar, BTN_NEUTRAL, 12).pack(side="left")

    dlg.wait_window(dlg)
    return resultado["ok"]


def _ensure_agendae_cfg(parent):
    """Si no existe agendae.cfg, pide credenciales al usuario y las crea.
    Devuelve True si el archivo existe (ya estaba o se acaba de crear), False si cancelo."""
    if os.path.exists(_agendae_cfg_path()):
        return True
    return _prompt_agendae_credentials(parent)


# ===========================================================================
# DATA EDITOR
# ===========================================================================

class DataEditor(tk.Frame):
    """Scrollable table for editing (Fecha MM/AA, Capital) rows.

    Per-row buttons: X delete, pen focus-fecha, + insert below.
    Bottom bar: Limpiar tabla | Cargar desde PDF  //  Cancelar | Continuar ->
    Window auto-sizes to content (capped at 88 % of screen height).
    MouseWheel works from anywhere inside the table area.
    """

    _MAX_H_FRAC = 0.88

    def __init__(self, parent, initial_rows=None,
                 on_continue=None, on_cancel=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_continue_cb = on_continue or (lambda rows: None)
        self._on_cancel_cb  = on_cancel  or (lambda: None)
        self._on_resize     = on_resize
        self._entries = []   # list of dicts, one per row
        self._persist_after_id = None
        self._total_lbl = None
        self._build_ui()
        for date, value in (initial_rows or []):
            fox = _fox()
            self._add_row(date_val=date, cap_val=fox.format_money(value)[1:])
        if not self._entries:
            self._add_row()
        self._update_total()
        self._chrome_h = None

    def fit(self):
        """Resize the outer master window to match this view's content."""
        self._auto_resize()

    def _escape(self):
        self._on_cancel_cb()

    # â”€â”€ Crash-recovery persistence â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def _persist_input(self):
        """Debounced write of current rows to input.txt for crash recovery."""
        if self._persist_after_id is not None:
            self.after_cancel(self._persist_after_id)
        self._persist_after_id = self.after(300, self._do_persist)

    def _do_persist(self):
        """Write current non-empty, valid rows to input.txt."""
        self._persist_after_id = None
        fox = _fox()
        rows = []
        for row in self._entries:
            fd = row["fecha_var"].get().strip()
            cd = row["cap_var"].get().strip()
            if fd and cd:
                try:
                    date = fox.normalize_date(fd)
                    value = fox.normalize_number(cd)
                    rows.append((date, value))
                except Exception:
                    pass
        fox.write_input_file(rows)

    def _build_ui(self):
        # Visual progress indicator at the top
        _draw_workflow_ribbon(self, step=0)
        
        tk.Label(self, text="Datos a calcular", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(16, 2))
        tk.Label(self, text="Fecha: MM/AA   Capital: numero (ej. 15000 o 1.500,50)",
                 font=FONT_SMALL, bg=BG, fg="#666").pack(pady=(0, 8))


        # Header â€” extra column for the action buttons
        hdr = tk.Frame(self, bg=ACCENT)
        hdr.pack(fill="x", padx=20)
        for txt, w in (("#", 3), ("Fecha", 10), ("Capital", 18), ("", 10)):
            tk.Label(hdr, text=txt, width=w, bg=ACCENT, fg=FG_LIGHT,
                     font=FONT_BOLD, anchor="w").pack(side="left", padx=6, pady=4)

        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=20, pady=(0, 4))
        self._canvas = tk.Canvas(outer, bg=BG_TABLE, highlightthickness=1,
                                 highlightbackground=BORDER)
        sb = tk.Scrollbar(outer, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._rf = tk.Frame(self._canvas, bg=BG_TABLE)
        self._cw = self._canvas.create_window((0, 0), window=self._rf, anchor="nw")
        self._rf.bind("<Configure>", lambda e: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfig(
            self._cw, width=e.width))
        # Scroll when cursor is over the empty canvas background
        self._canvas.bind("<MouseWheel>", self._on_scroll)

        # Total Capital Label
        self._total_lbl = tk.Label(self, text="Total: $0,00", font=FONT_BOLD,
                                   bg=BG, fg=ACCENT, anchor="e")
        self._total_lbl.pack(fill="x", padx=20, pady=(4, 0))

        bb = tk.Frame(self, bg=BG)
        bb.pack(fill="x", padx=20, pady=(4, 16))
        _styled_btn(bb, "Limpiar tabla",    self._clear_all,   BTN_DANGER,  14).pack(side="left", padx=(0, 6))
        _styled_btn(bb, "Cargar desde PDF", self._load_pdf,    BTN_NEUTRAL, 16).pack(side="left")
        # spacer pushes right-side buttons to the far right
        tk.Frame(bb, bg=BG).pack(side="left", fill="x", expand=True)
        _styled_btn(bb, "Volver",           self._on_cancel_cb, BTN_NEUTRAL, 10).pack(side="left", padx=(0, 6))
        _styled_btn(bb, "Continuar ->",     self._on_continue, ACCENT,      14).pack(side="left")

    # ------------------------------------------------------------------
    # Row management
    # ------------------------------------------------------------------

    def _row_bg(self, idx):
        return BG_TABLE if idx % 2 == 0 else ROW_ALT

    def _add_row(self, date_val="", cap_val="", insert_after=None):
        """Append a new row, or insert it immediately after insert_after index."""
        if insert_after is None:
            idx = len(self._entries)
        else:
            idx = insert_after + 1

        bg  = self._row_bg(idx)
        frm = tk.Frame(self._rf, bg=bg)

        if insert_after is None or idx >= len(self._entries):
            frm.pack(fill="x")
        else:
            frm.pack(fill="x", after=self._entries[insert_after]["frame"])

        num_lbl = tk.Label(frm, text=str(idx + 1), width=3, bg=bg,
                           fg="#999", font=FONT_SMALL, anchor="center")
        num_lbl.pack(side="left", padx=(4, 0), pady=3)

        fv = tk.StringVar(value=date_val)
        cv = tk.StringVar(value=cap_val)

        cv.trace_add("write", lambda *_: (self._persist_input(), self._update_total()))

        fe = tk.Entry(frm, textvariable=fv, font=FONT_NORMAL,
                      width=10, relief="solid", bd=1)
        fe.pack(side="left", padx=4, pady=3)

        ce = tk.Entry(frm, textvariable=cv, font=FONT_NORMAL,
                      width=18, relief="solid", bd=1, justify="right")
        ce.pack(side="left", padx=4, pady=3)
        ce.bind("<Tab>",    self._tab_from_capital)
        ce.bind("<Return>", self._enter_from_capital)

        btn_del  = tk.Button(frm, text="X", font=("Segoe UI", 9, "bold"),
                             bg=BTN_DANGER,  fg=FG_LIGHT, relief="flat", bd=0,
                             padx=5, pady=2, cursor="hand2", width=2)
        btn_edit = tk.Button(frm, text="~", font=("Segoe UI", 9),
                             bg=BTN_NEUTRAL, fg=FG_LIGHT, relief="flat", bd=0,
                             padx=5, pady=2, cursor="hand2", width=2)
        btn_add  = tk.Button(frm, text="+", font=("Segoe UI", 9, "bold"),
                             bg=ACCENT,      fg=FG_LIGHT, relief="flat", bd=0,
                             padx=5, pady=2, cursor="hand2", width=2)
        btn_add.pack(side="right",  padx=(0, 4), pady=3)
        btn_edit.pack(side="right", padx=(0, 2), pady=3)
        btn_del.pack(side="right",  padx=(0, 2), pady=3)

        row = {
            "frame":       frm,
            "num_lbl":     num_lbl,
            "fecha_var":   fv,
            "cap_var":     cv,
            "fecha_entry": fe,
            "cap_entry":   ce,
            "btn_del":     btn_del,
            "btn_edit":    btn_edit,
            "btn_add":     btn_add,
        }

        self._entries.insert(idx, row)
        self._wire_row(idx)
        self._bind_scroll_recursive(frm)
        self._renumber()
        self.after(50, lambda: self._canvas.yview_moveto(1.0))
        self.after(60, self._auto_resize)

    def _wire_row(self, idx):
        """Attach button commands for the row at idx."""
        row = self._entries[idx]

        def del_cmd(r=row):
            if len(self._entries) == 1:
                r["fecha_var"].set("")
                r["cap_var"].set("")
                r["fecha_entry"].focus_set()
                return
            r["frame"].destroy()
            self._entries.remove(r)
            self._renumber()
            self._recolor()
            self.after(60, self._auto_resize)
            self._update_total()

        def edit_cmd(r=row):
            r["fecha_entry"].focus_set()
            r["fecha_entry"].icursor("end")

        def add_cmd(r=row):
            i = self._entries.index(r)
            self._add_row(insert_after=i)

        row["btn_del"].config(command=del_cmd)
        row["btn_edit"].config(command=edit_cmd)
        row["btn_add"].config(command=add_cmd)

    def _renumber(self):
        for i, row in enumerate(self._entries):
            row["num_lbl"].config(text=str(i + 1))

    def _recolor(self):
        for i, row in enumerate(self._entries):
            bg = self._row_bg(i)
            row["frame"].config(bg=bg)
            row["num_lbl"].config(bg=bg)

    # ------------------------------------------------------------------
    # Scroll helpers
    # ------------------------------------------------------------------

    def _on_scroll(self, event):
        if event.delta:
            self._canvas.yview_scroll(-1 * (event.delta // 120), "units")
        elif event.num == 4:
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self._canvas.yview_scroll(1, "units")

    def _bind_scroll_recursive(self, widget):
        """Bind MouseWheel on widget and all its descendants."""
        widget.bind("<MouseWheel>", self._on_scroll)
        widget.bind("<Button-4>",   self._on_scroll)
        widget.bind("<Button-5>",   self._on_scroll)
        for child in widget.winfo_children():
            self._bind_scroll_recursive(child)

    # ------------------------------------------------------------------
    # Auto-resize window to content
    # ------------------------------------------------------------------

    def _auto_resize(self):
        self.update_idletasks()
        max_h = int(self.winfo_screenheight() * self._MAX_H_FRAC)
        if self._chrome_h is None:
            self._chrome_h = self.winfo_reqheight() - self._canvas.winfo_reqheight()
        # Clamp content so the whole window (bottom bar included) stays on screen.
        avail_content = max(max_h - self._chrome_h, 50)
        content_h = min(self._rf.winfo_reqheight(), avail_content)
        # Size the canvas to the content so the toplevel's pack-request matches
        # the geometry we set; otherwise tk squishes the bottom button bar to 1px
        # when the geometry is smaller than the requested size.
        self._canvas.configure(height=content_h)
        # Floor the width so the per-row buttons aren't clipped on any DPI/font.
        w = max(self.winfo_reqwidth(), self._rf.winfo_reqwidth() + 60)
        h = self._chrome_h + content_h
        if self._on_resize:
            self._on_resize(w, h)

    # ------------------------------------------------------------------
    # Tab / Enter keys on capital field
    # ------------------------------------------------------------------

    def _update_total(self):
        """Sum all capital entries and update the total label."""
        if not self._total_lbl:
            return
        
        fox = _fox()
        total = 0.0
        for row in self._entries:
            try:
                val = fox.normalize_number(row["cap_var"].get())
                total += val
            except Exception:
                pass
        
        self._total_lbl.config(text=f"Total: {fox.format_money(total)}")

    def _tab_from_capital(self, event):
        """Tab on last row appends a new row; elsewhere moves focus normally."""
        for i, row in enumerate(self._entries):
            if row["cap_entry"] is event.widget:
                if i == len(self._entries) - 1:
                    self._add_row()
                    self.after(80, lambda: self._entries[-1]["fecha_entry"].focus_set())
                    return "break"
                break

    def _enter_from_capital(self, event):
        """Enter always inserts a new row immediately after the current one."""
        for i, row in enumerate(self._entries):
            if row["cap_entry"] is event.widget:
                self._add_row(insert_after=i)
                self.after(80, lambda: self._entries[i + 1]["fecha_entry"].focus_set())
                return "break"

    # ------------------------------------------------------------------
    # Bottom-bar actions
    # ------------------------------------------------------------------

    def _clear_all(self):
        if not messagebox.askyesno(
                "Limpiar tabla",
                "Eliminar todas las filas?",
                parent=self):
            return
        for row in self._entries:
            row["frame"].destroy()
        self._entries.clear()
        self._canvas.yview_moveto(0.0)
        self._add_row()
        self._update_total()

    def _load_pdf(self):
        fox = _fox()
        planillas = os.path.join(fox.BASE_PATH, "PLANILLAS")
        os.makedirs(planillas, exist_ok=True)
        pdf_path = filedialog.askopenfilename(
            title="Seleccionar PDF",
            initialdir=planillas,
            filetypes=[("Archivos PDF", "*.pdf"), ("Todos", "*.*")],
            parent=self,
        )
        if not pdf_path:
            return
        try:
            rows = fox.load_input_from_pdf(pdf_path)
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo leer el PDF:\n{exc}", parent=self)
            return
        if not rows:
            messagebox.showerror(
                "PDF incompatible",
                "El PDF no contiene datos compatibles con este programa.",
                parent=self)
            return
        for row in self._entries:
            row["frame"].destroy()
        self._entries.clear()
        for date, value in rows:
            self._add_row(date_val=date, cap_val=fox.format_money(value)[1:])
        self._update_total()
        self.master._last_loaded_filename = pdf_path

    # ------------------------------------------------------------------
    # Validation and submit
    # ------------------------------------------------------------------

    def _on_continue(self):
        fox    = _fox()
        rows   = []
        errors = False
        for row in self._entries:
            fd = row["fecha_var"].get().strip()
            cd = row["cap_var"].get().strip()
            if not fd and not cd:
                continue
            ok_f = ok_c = True
            fe = row["fecha_entry"]
            ce = row["cap_entry"]
            try:
                fn = fox.normalize_date(fd)
                fe.config(bg=BG_TABLE)
            except Exception:
                fe.config(bg=ERROR_BG); ok_f = False; errors = True
            try:
                cn = fox.normalize_number(cd)
                ce.config(bg=BG_TABLE)
            except Exception:
                ce.config(bg=ERROR_BG); ok_c = False; errors = True
            if ok_f and ok_c:
                rows.append((fn, cn))
        if errors:
            messagebox.showerror(
                "Error en los datos",
                "Hay celdas en rojo con valores invalidos.\n\n"
                "Fecha: formato MM/AA (ej. 03/24)\n"
                "Capital: numero (ej. 15000 o 1.500,50)",
                parent=self)
            return
        if not rows:
            messagebox.showerror("Sin datos", "Ingrese al menos una fila.", parent=self)
            return
        self._on_continue_cb(fox.sort_by_month(rows))


# ===========================================================================
# TABLA OPTIONS
# ===========================================================================

class TablaOptions(tk.Frame):
    def __init__(self, parent, input_rows,
                 on_back=None, on_done=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_back_cb = on_back or (lambda: None)
        self._on_done_cb = on_done or (lambda: None)
        self._on_resize  = on_resize
        self._rows = input_rows
        self._csvs = _fox().get_csv_files()
        self._build_ui()

    def fit(self):
        self.update_idletasks()
        w = max(self.winfo_reqwidth(), 480)
        h = self.winfo_reqheight()
        if self._on_resize:
            self._on_resize(w, h)

    def _escape(self):
        self._on_back_cb()

    def _build_ui(self):
        # Visual progress indicator at the top
        _draw_workflow_ribbon(self, step=1)
        
        tk.Label(self, text="Seleccionar tabla (CSV)", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(20, 12))


        if not self._csvs:
            tk.Label(self, text="No se encontraron archivos CSV en la carpeta TABLAS.",
                     font=FONT_NORMAL, bg=BG, fg="#b71c1c", wraplength=400).pack(pady=20)
            _styled_btn(self, "Cerrar", self._on_back_cb, BTN_NEUTRAL, 12).pack()
            return

        lf = tk.Frame(self, bg=BG)
        lf.pack(padx=24, fill="x")
        tk.Label(lf, text="Tabla:", font=FONT_BOLD, bg=BG, fg=FG_DARK).pack(anchor="w")

        lbf = tk.Frame(lf, bg=BG)
        lbf.pack(fill="x", pady=(2, 10))
        sb = tk.Scrollbar(lbf, orient="vertical")
        self._lb = tk.Listbox(lbf, font=FONT_NORMAL, height=7,
                              yscrollcommand=sb.set, selectmode="single",
                              relief="solid", bd=1, activestyle="dotbox",
                              selectbackground=ACCENT, selectforeground=FG_LIGHT)
        sb.config(command=self._lb.yview)
        sb.pack(side="right", fill="y")
        self._lb.pack(side="left", fill="x", expand=True)
        for f in self._csvs:
            self._lb.insert("end", f)
        self._lb.selection_set(0)

        mf = tk.Frame(self, bg=BG)
        mf.pack(padx=24, fill="x", pady=(0, 16))
        tk.Label(mf, text="Multiplicador global:", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).pack(anchor="w")
        self._mv = tk.StringVar(value="1")
        tk.Entry(mf, textvariable=self._mv, font=FONT_NORMAL,
                 width=10, relief="solid", bd=1).pack(anchor="w", pady=(2, 0))

        bb = tk.Frame(self, bg=BG)
        bb.pack(padx=24, fill="x", pady=(0, 20))
        _styled_btn(bb, "Generar PDF", self._generate, ACCENT,      14).pack(side="right")
        _styled_btn(bb, "Volver",      self._on_back_cb, BTN_NEUTRAL, 10).pack(side="right", padx=(0, 6))

    def _generate(self):
        sel = self._lb.curselection()
        if not sel:
            messagebox.showerror("Sin seleccion", "Seleccione un CSV.", parent=self)
            return
        try:
            mult = float(self._mv.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Error", "El multiplicador debe ser un numero.", parent=self)
            return

        # PDF Naming Dialog
        suggested = getattr(self.master, "_last_loaded_filename", "") or ""
        
        selected_csv = self._lb.get(sel[0]) if sel else None
        current_mult = mult

        def handle_pdf_data(data):
            admin, edif, unid = data
            filename = f"{admin} {edif} {unid}".strip().replace("  ", " ")
            if not filename:
                filename = "Reporte"

            res_file = _fox().from_tabla(
                self._rows,
                selected_csv,
                current_mult,
                filename,
                admin, edif, unid
            )
            self.master._last_loaded_filename = res_file
            messagebox.showinfo("Listo", f"PDF generado:\n{os.path.basename(res_file)}", parent=self)
            _open_pdf(res_file)
            self.master._generate_done()

        for widget in self.winfo_children():
            widget.destroy()

        dlg = SavePDFDialog(self, suggested, on_ok=handle_pdf_data, on_back=self._build_ui)
        dlg.pack(fill="both", expand=True)
class PercentOptions(tk.Frame):
    def __init__(self, parent, input_rows,
                 on_back=None, on_done=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_back_cb = on_back or (lambda: None)
        self._on_done_cb = on_done or (lambda: None)
        self._on_resize  = on_resize
        self._rows = input_rows
        self._build_ui()

    def fit(self):
        self.update_idletasks()
        w = max(self.winfo_reqwidth(), 420)
        h = self.winfo_reqheight()
        if self._on_resize:
            self._on_resize(w, h)

    def _escape(self):
        self._on_back_cb()

    def _build_ui(self):
        # Visual progress indicator at the top
        _draw_workflow_ribbon(self, step=1)
        
        tk.Label(self, text="Calculo por porcentaje", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(20, 12))
        form = tk.Frame(self, bg=BG)
        form.pack(padx=32, fill="x")

        tk.Label(form, text="Porcentaje base mensual (%):", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).grid(row=0, column=0, sticky="w", pady=(0, 4))
        self._pv = tk.StringVar()
        tk.Entry(form, textvariable=self._pv, font=FONT_NORMAL,
                 width=12, relief="solid", bd=1).grid(row=1, column=0, sticky="w", pady=(0, 16))

        tk.Label(form, text="Desplazar mes:", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).grid(row=2, column=0, sticky="w", pady=(0, 2))
        tk.Label(form, text="(0 = mes actual, +2 = dos meses adelante, -1 = mes anterior)",
                 font=FONT_SMALL, bg=BG, fg="#777", wraplength=340,
                 justify="left").grid(row=3, column=0, sticky="w", pady=(0, 4))
        self._sv = tk.StringVar(value="0")
        tk.Entry(form, textvariable=self._sv, font=FONT_NORMAL,
                 width=8, relief="solid", bd=1).grid(row=4, column=0, sticky="w")

        bb = tk.Frame(self, bg=BG)
        bb.pack(padx=24, fill="x", pady=(24, 20))
        _styled_btn(bb, "Generar PDF", self._generate, ACCENT,      14).pack(side="right")
        _styled_btn(bb, "Volver",      self._on_back_cb, BTN_NEUTRAL, 10).pack(side="right", padx=(0, 6))

    def _generate(self):
        try:
            pct = float(self._pv.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Error",
                                 "Ingrese un porcentaje valido (ej. 5 o 3,5).", parent=self)
            return

        shift_raw = self._sv.get().strip()
        shift = 0
        if shift_raw and shift_raw not in ("0", "+0", "-0"):
            try:
                shift = int(shift_raw)
            except ValueError:
                messagebox.showerror("Error",
                                     "Desplazar mes debe ser un numero entero (ej. 0, 2, -1).",
                                     parent=self)
                return
            if abs(shift) > 120:
                if not messagebox.askyesno(
                        "Desplazamiento inusual",
                        f"El desplazamiento es de {shift} meses ({abs(shift) // 12} aÃ±os aprox.).\n"
                        "Â¿Continuar de todas formas?",
                        parent=self):
                    return

        today = datetime.today()
        total_months = (today.year * 12 + today.month - 1) + shift
        ref_year  = total_months // 12
        ref_month = total_months %  12 + 1
        ref_date  = datetime(ref_year, ref_month, 1)

        # PDF Naming Dialog
        suggested = getattr(self.master, "_last_loaded_filename", "") or ""
        
        current_pct = pct
        current_ref_date = ref_date

        def handle_pdf_data(data):
            admin, edif, unid = data
            filename = f"{admin} {edif} {unid}".strip().replace("  ", " ")
            if not filename:
                filename = "Reporte"

            try:
                path = _fox().from_percent(
                    self._rows,
                    current_pct,
                    current_ref_date,
                    filename,
                    admin, edif, unid
                )
                self.master._last_loaded_filename = path
                messagebox.showinfo("Listo", f"PDF generado:\n\n{path}", parent=self)
                _open_pdf(path)
                self._on_done_cb()
            except Exception as exc:
                messagebox.showerror("Error al generar PDF", str(exc), parent=self)

        for widget in self.winfo_children():
            widget.destroy()

        dlg = SavePDFDialog(self, suggested, on_ok=handle_pdf_data, on_back=self._build_ui)
        dlg.pack(fill="both", expand=True)


# ===========================================================================
# SCRAPER CONFIG
# ===========================================================================

class ScraperConfig(tk.Frame):
    """Editor para TABLAS/config.txt: retencion, lista de tablas y ejecucion del scraper.

    Modelado sobre DataEditor: filas scrollables con Nombre y URL, botones + / - en
    cada fila, y guardado automatico (debounced) de config.txt en cada cambio.
    """

    _MAX_H_FRAC = 0.88

    def __init__(self, parent, on_back=None, on_done=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_back_cb = on_back or (lambda: None)
        self._on_done_cb = on_done or (lambda: None)
        self._on_resize = on_resize
        self._entries = []   # list of dicts, one per row
        self._persist_after_id = None
        self._ret_var = None
        self._build_ui()
        self._load_config()
        # Siempre dejar una fila vacia al final para agregar nuevas entradas
        self._add_row()
        self._chrome_h = None

    def fit(self):
        """Resize the outer master window to match this view's content."""
        self._auto_resize()

    def _escape(self):
        self._on_back_cb()

    # ------------------------------------------------------------------
    # Crash-recovery persistence (auto-save config.txt on any change)
    # ------------------------------------------------------------------
    def _persist_config(self):
        """Debounced write of current rows + retention to config.txt."""
        if self._persist_after_id is not None:
            self.after_cancel(self._persist_after_id)
        self._persist_after_id = self.after(300, self._do_persist)

    def _do_persist(self):
        """Write current retention and rows to config.txt."""
        self._persist_after_id = None
        try:
            retencion = int(self._ret_var.get().strip())
        except ValueError:
            retencion = 6
            self._ret_var.set("6")
        scraper = _import_scraper()
        rows = []
        for row in self._entries:
            name = row["name_var"].get().strip()
            url = row["url_var"].get().strip()
            if name and url:
                rows.append({"name": name, "url": url})
        try:
            scraper.guardar_configuracion(retencion, rows)
        except Exception:
            pass  # best effort; config will be retried on next change

    def _on_entry_change(self):
        """Called when any row field changes: persist, recolor, and ensure an empty row at the bottom."""
        self._persist_config()
        self._recolor()
        # Si la ultima fila tiene contenido, agregar una vacia despues
        if self._entries:
            last = self._entries[-1]
            if last["name_var"].get().strip() and last["url_var"].get().strip():
                self._add_row()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        _draw_workflow_ribbon(self, step=2)

        tk.Label(self, text="Configuracion del scraper", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(16, 2))
        tk.Label(self, text="Editar TABLAS/config.txt", font=FONT_SMALL,
                 bg=BG, fg="#666").pack(pady=(0, 8))

        tk.Label(self, text="Tablas configuradas:", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).pack(anchor="w", padx=20, pady=(12, 2))

        # Header — extra column for the action buttons
        hdr = tk.Frame(self, bg=ACCENT)
        hdr.pack(fill="x", padx=20)
        for txt, w in (("Nombre", 22), ("URL", 44), ("", 10)):
            tk.Label(hdr, text=txt, width=w, bg=ACCENT, fg=FG_LIGHT,
                     font=FONT_BOLD, anchor="w").pack(side="left", padx=6, pady=4)

        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=20, pady=(0, 4))
        self._canvas = tk.Canvas(outer, bg=BG_TABLE, highlightthickness=1,
                                 highlightbackground=BORDER)
        sb = tk.Scrollbar(outer, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._rf = tk.Frame(self._canvas, bg=BG_TABLE)
        self._cw = self._canvas.create_window((0, 0), window=self._rf, anchor="nw")
        self._rf.bind("<Configure>", lambda e: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfig(
            self._cw, width=e.width))
        self._canvas.bind("<MouseWheel>", self._on_scroll)

        # Retencion (debajo de las tablas)
        rf = tk.Frame(self, bg=BG)
        rf.pack(fill="x", padx=20, pady=(8, 0))
        tk.Label(rf, text="Retencion de snapshots (meses):", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).pack(anchor="w")
        self._ret_var = tk.StringVar(value="6")
        tk.Entry(rf, textvariable=self._ret_var, font=FONT_NORMAL,
                 width=10, relief="solid", bd=1).pack(anchor="w", pady=(2, 0))
        self._ret_var.trace_add("write", lambda *_: self._on_entry_change())

        # Barra inferior
        bb = tk.Frame(self, bg=BG)
        bb.pack(fill="x", padx=20, pady=(4, 16))
        _styled_btn(bb, "Volver", self._on_back_cb, BTN_NEUTRAL, 10).pack(side="right", padx=(0, 6))
        _styled_btn(bb, "Ejecutar scraper ahora", self._run_scraper, ACCENT, 16).pack(side="right")

    # ------------------------------------------------------------------
    # Row management
    # ------------------------------------------------------------------
    def _row_bg(self, idx):
        return BG_TABLE if idx % 2 == 0 else ROW_ALT

    def _add_row(self, name_val="", url_val="", insert_after=None):
        """Append a new row, or insert it immediately after insert_after index."""
        if insert_after is None:
            idx = len(self._entries)
        else:
            idx = insert_after + 1

        bg = self._row_bg(idx)
        frm = tk.Frame(self._rf, bg=bg)

        if insert_after is None or idx >= len(self._entries):
            frm.pack(fill="x")
        else:
            frm.pack(fill="x", after=self._entries[insert_after]["frame"])

        nv = tk.StringVar(value=name_val)
        uv = tk.StringVar(value=url_val)
        nv.trace_add("write", lambda *_: self._on_entry_change())
        uv.trace_add("write", lambda *_: self._on_entry_change())

        ne = tk.Entry(frm, textvariable=nv, font=FONT_NORMAL,
                      width=22, relief="solid", bd=1)
        ne.pack(side="left", padx=4, pady=3)

        ue = tk.Entry(frm, textvariable=uv, font=FONT_NORMAL,
                      width=44, relief="solid", bd=1)
        ue.pack(side="left", padx=4, pady=3)

        btn_del = tk.Button(frm, text="-", font=("Segoe UI", 9, "bold"),
                            bg=BTN_DANGER, fg=FG_LIGHT, relief="flat", bd=0,
                            padx=5, pady=2, cursor="hand2", width=2)
        btn_add = tk.Button(frm, text="+", font=("Segoe UI", 9, "bold"),
                            bg=ACCENT, fg=FG_LIGHT, relief="flat", bd=0,
                            padx=5, pady=2, cursor="hand2", width=2)
        btn_add.pack(side="right", padx=(0, 4), pady=3)
        btn_del.pack(side="right", padx=(0, 2), pady=3)

        row = {
            "frame": frm,
            "name_var": nv,
            "url_var": uv,
            "name_entry": ne,
            "url_entry": ue,
            "btn_del": btn_del,
            "btn_add": btn_add,
        }

        self._entries.insert(idx, row)
        self._wire_row(idx)
        self._bind_scroll_recursive(frm)
        self._renumber()
        self.after(50, lambda: self._canvas.yview_moveto(1.0))
        self.after(60, self._auto_resize)

    def _wire_row(self, idx):
        """Attach button commands for the row at idx."""
        row = self._entries[idx]

        def del_cmd(r=row, i=idx):
            if len(self._entries) == 1:
                r["name_var"].set("")
                r["url_var"].set("")
                r["name_entry"].focus_set()
                return
            r["frame"].destroy()
            self._entries.remove(r)
            self._renumber()
            self._recolor()
            self._persist_config()
            self.after(60, self._auto_resize)

        def add_cmd(r=row):
            i = self._entries.index(r)
            self._add_row(insert_after=i)

        row["btn_del"].config(command=del_cmd)
        row["btn_add"].config(command=add_cmd)

    def _renumber(self):
        pass  # row numbers not needed for scraper config

    def _recolor(self):
        for i, row in enumerate(self._entries):
            bg = self._row_bg(i)
            row["frame"].config(bg=bg)

    # ------------------------------------------------------------------
    # Scroll helpers
    # ------------------------------------------------------------------
    def _on_scroll(self, event):
        if event.delta:
            self._canvas.yview_scroll(-1 * (event.delta // 120), "units")
        elif event.num == 4:
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self._canvas.yview_scroll(1, "units")

    def _bind_scroll_recursive(self, widget):
        """Bind MouseWheel on widget and all its descendants."""
        widget.bind("<MouseWheel>", self._on_scroll)
        widget.bind("<Button-4>", self._on_scroll)
        widget.bind("<Button-5>", self._on_scroll)
        for child in widget.winfo_children():
            self._bind_scroll_recursive(child)

    # ------------------------------------------------------------------
    # Auto-resize window to content
    # ------------------------------------------------------------------
    def _auto_resize(self):
        self.update_idletasks()
        max_h = int(self.winfo_screenheight() * self._MAX_H_FRAC)
        if self._chrome_h is None:
            self._chrome_h = self.winfo_reqheight() - self._canvas.winfo_reqheight()
        avail_content = max(max_h - self._chrome_h, 50)
        content_h = min(self._rf.winfo_reqheight(), avail_content)
        self._canvas.configure(height=content_h)
        w = max(self.winfo_reqwidth(), self._rf.winfo_reqwidth() + 60)
        h = self._chrome_h + content_h
        if self._on_resize:
            self._on_resize(w, h)

    # ------------------------------------------------------------------
    # Carga de config.txt
    # ------------------------------------------------------------------
    def _load_config(self):
        scraper = _import_scraper()
        try:
            retencion, tablas = scraper.leer_configuracion()
        except FileNotFoundError:
            self._ret_var.set("6")
            self._entries = []
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo leer config.txt:\n{e}", parent=self)
            return
        self._ret_var.set(str(retencion))
        self._entries = []
        for t in tablas:
            self._add_row(name_val=t["name"], url_val=t["url"])

    # ------------------------------------------------------------------
    # Ejecutar scraper
    # ------------------------------------------------------------------
    def _run_scraper(self):
        scraper = _import_scraper()
        win = tk.Toplevel(self)
        win.title("Actualizando tablas...")
        win.configure(bg=BG)
        win.grab_set()
        tk.Label(win, text="Conectando con el servidor...",
                 font=FONT_NORMAL, bg=BG, fg=FG_DARK, wraplength=360).pack(pady=(40, 16))
        bar = ttk.Progressbar(win, mode="indeterminate", length=300)
        bar.pack(padx=50)
        bar.start(12)
        win.update_idletasks()
        w = max(win.winfo_reqwidth(), 400)
        h = win.winfo_reqheight()
        win.resizable(False, False)
        _center(win, w, h)

        def run():
            try:
                scraper.run_scrape()
                win.after(0, lambda: _done(True, None))
            except Exception as exc:
                win.after(0, lambda e=exc: _done(False, e))

        def _done(ok, exc):
            bar.stop()
            win.destroy()
            if ok:
                messagebox.showinfo("Listo", "Tablas actualizadas correctamente.", parent=self)
            else:
                messagebox.showerror("Error",
                                     f"No se pudieron actualizar las tablas:\n{exc}", parent=self)

        threading.Thread(target=run, daemon=True).start()


# ===========================================================================
# MAIN WINDOW
# ===========================================================================

class MainWindow(tk.Tk):
    """Single-window view controller.

    All views (menu, data editor, tabla/percent options) swap into this one root
    window â€” no separate toplevels. Closing the window cleans up input.txt.
    """

    def __init__(self):
        super().__init__()
        self.title("FOX")
        self.configure(bg=BG)
        self._rows = None
        self._mode = "tabla"
        self._view = None
        self.protocol("WM_DELETE_WINDOW", self._cleanup_and_exit)
        self._show_menu()

    # ------------------------------------------------------------------
    # View management
    # ------------------------------------------------------------------

    def _set_view(self, frame):
        """Tear down the current view, pack the new one, then fit it to content."""
        if self._view is not None:
            self._view.destroy()
        self._view = frame
        frame.pack(fill="both", expand=True)
        frame.fit()
        self.update_idletasks()
        # Route Escape (back/cancel) from anywhere inside this view.
        self.unbind_all("<Escape>")
        if hasattr(frame, "_escape"):
            self.bind_all("<Escape>", lambda e: frame._escape())
        self.update_idletasks()

    # ------------------------------------------------------------------
    # Views
    # ------------------------------------------------------------------

    def _show_menu(self):
        self.title("FOX")
        self.resizable(False, False)
        self.unbind_all("<Escape>")
        if self._view is not None:
            self._view.destroy()

        f = tk.Frame(self, bg=BG)
        self._view = f
        f.pack(fill="both", expand=True)

        tk.Label(f, text="FOX", font=("Segoe UI", 38, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(36, 2))
        tk.Label(f, text="Actualizador de valores",
                 font=FONT_NORMAL, bg=BG, fg="#555").pack(pady=(0, 36))

        bf = tk.Frame(f, bg=BG)
        bf.pack(fill="x", padx=40)
        bf.columnconfigure(0, weight=1)
        for i, (label, cmd, color) in enumerate([
            ("Tablas",                      lambda: self._start_flow("tabla"),      ACCENT),
            ("Porcentaje",                  lambda: self._start_flow("porcentaje"), ACCENT),
            ("Actualizar tablas (scraper)", self._run_scraper,                      BTN_NEUTRAL),
        ]):
            _styled_btn(bf, label, cmd, color, width=0).grid(
                row=i, column=0, sticky="ew", pady=7)

        tk.Label(f, text="", bg=BG).pack(expand=True)
        tk.Label(f, text=f"v{_app_version()}", font=FONT_SMALL, bg=BG, fg="#ccc").pack(pady=(0, 10))

        self.update_idletasks()
        w = max(self.winfo_reqwidth(), 440)
        h = self.winfo_reqheight()
        _center(self, w, h)

    def _start_flow(self, mode):
        """Begin the Tablas or Porcentaje flow â€” seed the editor, then swap."""
        self._mode = mode
        initial = _fox().read_input_file() or []
        self._show_editor(initial)

    def _show_editor(self, initial):
        ed = DataEditor(
            self, initial,
            on_continue=self._editor_continue,
            on_cancel=self._show_menu,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Datos a calcular")
        self.resizable(True, True)
        self._set_view(ed)

    def _editor_continue(self, rows):
        self._rows = rows
        if self._mode == "porcentaje":
            self._show_percent_options()
        else:
            self._show_tabla_options()

    def _back_to_editor(self):
        self._show_editor(self._rows)

    def _show_tabla_options(self):
        op = TablaOptions(
            self, self._rows,
            on_back=self._back_to_editor,
            on_done=self._generate_done,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Configuración de tabla")
        self.resizable(False, False)
        self._set_view(op)

    def _show_percent_options(self):
        op = PercentOptions(
            self, self._rows,
            on_back=self._back_to_editor,
            on_done=self._generate_done,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Configuración porcentual")
        self.resizable(False, False)
        self._set_view(op)

    def _generate_done(self):
        """Fully reset to a fresh menu after a PDF has been generated."""
        # Delete crash-recovery file after successful output
        try:
            inp = os.path.join(_fox().BASE_PATH, "input.txt")
            if os.path.exists(inp):
                os.remove(inp)
        except Exception:
            pass
        self._rows = None
        self._show_menu()

    def _cleanup_and_exit(self):
        self.destroy()

    def _run_scraper(self):
        """Open the scraper configuration view (edit TABLAS/config.txt + run scraper)."""
        # Primera ejecucion: pedir credenciales de agendae.com.ar si faltan
        if not _ensure_agendae_cfg(self):
            return  # El usuario cancelo; no abrimos la vista del scraper
        sc = ScraperConfig(
            self,
            on_back=self._show_menu,
            on_done=self._show_menu,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Configuracion del scraper")
        self.resizable(False, False)
        self._set_view(sc)


# ===========================================================================
# ENTRY POINT
# ===========================================================================

def run_app():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    run_app()



