import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import os, threading, sys, subprocess

# ── Auto-instalar Pillow si no está ──────────────────────────────────────────
try:
    from PIL import Image, ImageTk
    PIL_OK = True
except ImportError:
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "pillow", "--quiet"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        from PIL import Image, ImageTk
        PIL_OK = True
    except Exception:
        PIL_OK = False

# ── Audio: solo winsound (incluido en Windows, sin instalar nada) ─────────────
try:
    import winsound
    AUDIO_OK = True
except ImportError:
    AUDIO_OK = False   # Linux/Mac: simplemente no suena

from backend import GestionBackend, RegistroInteres

# ─── Rutas de assets ──────────────────────────────────────────────────────────
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
IMG_DIR   = os.path.join(BASE_DIR, "assets", "images")
AUDIO_DIR = os.path.join(BASE_DIR, "assets", "audio")

# ─── Paleta ───────────────────────────────────────────────────────────────────
BG_DARK  = "#0b0b14"
BG_CARD  = "#12121f"
BG_INPUT = "#1c1c30"
BG_PANEL = "#161625"
ACCENT   = "#e94560"
ACCENT2  = "#f1c40f"
GREEN    = "#2ecc71"
WHITE    = "#f0f0f0"
GRAY     = "#7a7a9a"
GRAY2    = "#4a4a6a"

_audio_thread = None

def stop_audio():
    global _audio_thread
    _audio_thread = None
    if AUDIO_OK:
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass

def play_audio(concierto_id):
    """Busca un .wav para el concierto y lo reproduce en loop en hilo aparte."""
    global _audio_thread
    stop_audio()
    if not AUDIO_OK:
        return
    path = os.path.join(AUDIO_DIR, f"concierto_{concierto_id}.wav")
    if not os.path.exists(path):
        return

    def _loop():
        while _audio_thread is threading.current_thread():
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME)
            except Exception:
                break

    _audio_thread = threading.Thread(target=_loop, daemon=True)
    _audio_thread.start()

def load_img(concierto_id, w=580, h=155):
    # Con Pillow: soporta jpg, jpeg, png, webp y redimensiona
    if PIL_OK:
        for ext in ("jpg", "jpeg", "png", "webp", "gif"):
            path = os.path.join(IMG_DIR, f"concierto_{concierto_id}.{ext}")
            if os.path.exists(path):
                try:
                    img = Image.open(path).resize((w, h), Image.LANCZOS)
                    return ImageTk.PhotoImage(img)
                except Exception:
                    pass
    # Sin Pillow: tkinter soporta PNG y GIF nativamente en Windows
    for ext in ("png", "gif"):
        path = os.path.join(IMG_DIR, f"concierto_{concierto_id}.{ext}")
        if os.path.exists(path):
            try:
                return tk.PhotoImage(file=path)
            except Exception:
                pass
    return None


# ─── App ──────────────────────────────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.back = GestionBackend()
        self.title("Fila de Interés — Conciertos")
        self.geometry("640x740")
        self.resizable(False, False)
        self.configure(bg=BG_DARK)
        self.protocol("WM_DELETE_WINDOW", self._cerrar)

        self.cont = tk.Frame(self, bg=BG_DARK)
        self.cont.place(x=0, y=0, relwidth=1, relheight=1)
        self._loop     = None
        self._img_refs = []
        self.ir_registro()

    def _cerrar(self):
        stop_audio()
        self.destroy()

    def limpiar(self):
        stop_audio()
        if self._loop:
            self.after_cancel(self._loop)
            self._loop = None
        self._img_refs = []
        for w in self.cont.winfo_children():
            w.destroy()

    def _sep(self, parent, color=ACCENT):
        tk.Frame(parent, bg=color, height=2).pack(fill="x", padx=40, pady=(0, 12))

    # ── PANTALLA 1: Registro ──────────────────────────────────────────────────
    def ir_registro(self):
        self.limpiar()
        self.back.sesion["usuario"]  = None
        self.back.sesion["registro"] = None

        tk.Label(self.cont, text="🎵", font=("Helvetica", 36),
                 bg=BG_DARK).pack(pady=(38, 0))
        tk.Label(self.cont, text="FILA DE INTERÉS",
                 font=("Georgia", 24, "bold"), bg=BG_DARK, fg=WHITE).pack()
        tk.Label(self.cont,
                 text="Reserva tu lugar antes de que abran las preventas",
                 font=("Georgia", 9, "italic"), bg=BG_DARK, fg=GRAY).pack(pady=(2, 6))
        self._sep(self.cont)

        info = tk.Frame(self.cont, bg="#1a1030", pady=10, padx=18)
        info.pack(padx=60, fill="x", pady=(0, 14))
        tk.Label(info, text="¿Cómo funciona?",
                 font=("Georgia", 10, "bold"), bg="#1a1030", fg=ACCENT).pack(anchor="w")
        tk.Label(info,
                 text=(
                     "1. Regístrate e ingresa al sistema.\n"
                     "2. Elige el concierto de tu interés y únete a la fila virtual.\n"
                     "3. Cuando abran las preventas, comprarás según el orden\n"
                     "   en que llegaste. ¡El primero en llegar, primero en comprar!"
                 ),
                 font=("Courier", 8), bg="#1a1030", fg=GRAY,
                 justify="left").pack(anchor="w", pady=(4, 0))

        frm = tk.Frame(self.cont, bg=BG_PANEL, padx=22, pady=18,
                       highlightbackground=GRAY2, highlightthickness=1)
        frm.pack(padx=60, fill="x")

        def campo(lbl):
            tk.Label(frm, text=lbl, bg=BG_PANEL, fg=GRAY,
                     font=("Courier", 8)).pack(anchor="w")
            e = tk.Entry(frm, font=("Courier", 12), bg=BG_INPUT, fg=WHITE,
                         relief="flat", insertbackground=ACCENT,
                         highlightbackground=GRAY2, highlightthickness=1,
                         highlightcolor=ACCENT)
            e.pack(fill="x", pady=(3, 12), ipady=6)
            return e

        self.e_nombre = campo("Nombre completo")
        self.e_tel    = campo("Teléfono")

        tk.Button(frm, text="▶  INGRESAR AL SISTEMA", command=self.login,
                  bg=ACCENT, fg=WHITE, font=("Courier", 11, "bold"),
                  relief="flat", cursor="hand2", pady=10,
                  activebackground="#c0392b", activeforeground=WHITE
                  ).pack(fill="x")

    def login(self):
        nombre = self.e_nombre.get().strip()
        tel    = self.e_tel.get().strip()
        if not nombre or not tel:
            messagebox.showerror("Aviso", "Por favor ingresa todos los datos.")
            return
        if tel not in self.back.usuarios_db:
            from backend import Usuario
            self.back.usuarios_db[tel] = Usuario(
                self.back.cont_usuarios[0], nombre, tel)
            self.back.cont_usuarios[0] += 1
        usuario        = self.back.usuarios_db[tel]
        usuario.nombre = nombre
        self.back.sesion["usuario"] = usuario
        concierto, reg = self.back.buscar_en_filas(usuario.id_usuario)
        if concierto:
            self.back.sesion["registro"] = reg
            self.ir_fila(concierto)
        else:
            self.ir_conciertos()

    # ── PANTALLA 2: Selección de conciertos ───────────────────────────────────
    def ir_conciertos(self):
        self.limpiar()
        usuario = self.back.sesion["usuario"]

        tk.Label(self.cont, text=f"Hola, {usuario.nombre} 👋",
                 font=("Georgia", 14), bg=BG_DARK, fg=WHITE).pack(pady=(20, 2))
        tk.Label(self.cont, text="SELECCIONA EL CONCIERTO DE TU INTERÉS",
                 font=("Courier", 10, "bold"), bg=BG_DARK, fg=ACCENT).pack()
        tk.Label(self.cont,
                 text="Únete a la fila virtual y asegura tu lugar para cuando abran las preventas",
                 font=("Georgia", 8, "italic"), bg=BG_DARK, fg=GRAY,
                 wraplength=480).pack(pady=(2, 6))
        self._sep(self.cont)

        # Área con scroll
        outer = tk.Frame(self.cont, bg=BG_DARK)
        outer.pack(fill="both", expand=True, padx=28)

        cv = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0)
        sb = tk.Scrollbar(outer, orient="vertical", command=cv.yview)
        sf = tk.Frame(cv, bg=BG_DARK)
        sf.bind("<Configure>",
                lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0, 0), window=sf, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        cv.bind_all("<MouseWheel>",
                    lambda e: cv.yview_scroll(int(-1*(e.delta/120)), "units"))

        ahora = datetime.now()
        for c in self.back.conciertos:
            self._card_concierto(sf, c, ahora)

        tk.Button(self.cont, text="Cerrar sesión", command=self.ir_registro,
                  bg=BG_PANEL, fg=GRAY, relief="flat",
                  font=("Courier", 8)).pack(fill="x", padx=28, pady=8)

    def _card_concierto(self, parent, c, ahora):
        apertura = datetime.strptime(c["apertura_preventa"], "%Y-%m-%d %H:%M:%S")

        card = tk.Frame(parent, bg=BG_CARD,
                        highlightbackground=GRAY2, highlightthickness=1)
        card.pack(fill="x", pady=6)

        # Imagen (o placeholder)
        img_frame = tk.Frame(card, bg="#0a0a18", height=155)
        img_frame.pack(fill="x")
        img_frame.pack_propagate(False)

        photo = load_img(c["id"], w=580, h=155)
        if photo:
            self._img_refs.append(photo)
            tk.Label(img_frame, image=photo, bg="#0a0a18").pack(fill="both", expand=True)
        else:
            ph = tk.Frame(img_frame, bg="#0e0e1e")
            ph.pack(fill="both", expand=True)
            tk.Label(ph, text="📷", font=("Helvetica", 26),
                     bg="#0e0e1e", fg=GRAY2).place(relx=0.5, rely=0.30, anchor="center")
            tk.Label(ph, text=f"Agrega la foto: assets/images/concierto_{c['id']}.jpg",
                     font=("Courier", 7), bg="#0e0e1e", fg=GRAY2
                     ).place(relx=0.5, rely=0.62, anchor="center")

        # Info
        info = tk.Frame(card, bg=BG_CARD, padx=14, pady=8)
        info.pack(fill="x")

        left = tk.Frame(info, bg=BG_CARD)
        left.pack(side="left", fill="both", expand=True)
        tk.Label(left, text=c["nombre"], font=("Georgia", 11, "bold"),
                 bg=BG_CARD, fg=WHITE, anchor="w").pack(anchor="w")
        tk.Label(left, text=f"📅  Concierto: {c['fecha_concierto']}",
                 font=("Courier", 8), bg=BG_CARD, fg=GRAY, anchor="w").pack(anchor="w", pady=1)
        tk.Label(left, text=f"📍  {c['lugar']}",
                 font=("Courier", 8), bg=BG_CARD, fg=GRAY, anchor="w").pack(anchor="w")
        tk.Label(left, text=f"👥  {c['fila'].tamanio} persona(s) en la fila",
                 font=("Courier", 8), bg=BG_CARD, fg=GRAY, anchor="w").pack(anchor="w", pady=1)

        # Contador derecha
        right = tk.Frame(info, bg=BG_CARD)
        right.pack(side="right", anchor="n", padx=(8, 0))
        diff = apertura - ahora
        if diff.total_seconds() > 0:
            h = int(diff.total_seconds()//3600)
            m = int((diff.total_seconds()%3600)//60)
            s = int(diff.total_seconds()%60)
            cnt_txt, cnt_col = f"{h:02d}:{m:02d}:{s:02d}", ACCENT2
        else:
            cnt_txt, cnt_col = "ABIERTA", GREEN
        tk.Label(right, text="preventa en:", font=("Courier", 7),
                 bg=BG_CARD, fg=GRAY).pack(anchor="e")
        cnt_lbl = tk.Label(right, text=cnt_txt,
                           font=("Courier", 16, "bold"), bg=BG_CARD, fg=cnt_col)
        cnt_lbl.pack(anchor="e")
        c["_cnt_lbl"] = cnt_lbl
        self._tick(c, apertura)

        tk.Frame(card, bg=GRAY2, height=1).pack(fill="x", padx=14)

        btn_row = tk.Frame(card, bg=BG_CARD, pady=8, padx=14)
        btn_row.pack(fill="x")
        tk.Button(btn_row, text="✚  UNIRME A LA FILA DE INTERÉS",
                  command=lambda con=c: self.entrar_fila(con),
                  bg=ACCENT, fg=WHITE, font=("Courier", 9, "bold"),
                  relief="flat", cursor="hand2", pady=7,
                  activebackground="#c0392b", activeforeground=WHITE
                  ).pack(fill="x")

    def _tick(self, c, apertura):
        lbl = c.get("_cnt_lbl")
        if not lbl:
            return
        try:
            if not lbl.winfo_exists():
                return
        except Exception:
            return
        diff = apertura - datetime.now()
        try:
            if diff.total_seconds() > 0:
                h = int(diff.total_seconds()//3600)
                m = int((diff.total_seconds()%3600)//60)
                s = int(diff.total_seconds()%60)
                lbl.config(text=f"{h:02d}:{m:02d}:{s:02d}", fg=ACCENT2)
                self.after(1000, lambda: self._tick(c, apertura))
            else:
                lbl.config(text="ABIERTA", fg=GREEN)
        except tk.TclError:
            pass

    def entrar_fila(self, concierto):
        reg = RegistroInteres(self.back.cont_regs[0],
                              self.back.sesion["usuario"], concierto)
        self.back.cont_regs[0] += 1
        concierto["fila"].encolar(reg)
        self.back.sesion["registro"] = reg
        self.ir_fila(concierto)

    # ── PANTALLA 3: Sala de espera ────────────────────────────────────────────
    def ir_fila(self, concierto):
        self.limpiar()
        reg = self.back.sesion["registro"]
        play_audio(concierto["id"])

        # Banner imagen
        banner = tk.Frame(self.cont, bg="#0a0a18", height=130)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        photo = load_img(concierto["id"], w=640, h=130)
        if photo:
            self._img_refs.append(photo)
            tk.Label(banner, image=photo, bg="#0a0a18").pack(fill="both", expand=True)
        else:
            ph = tk.Frame(banner, bg="#0d0d1e")
            ph.pack(fill="both", expand=True)
            tk.Label(ph, text=concierto["nombre"],
                     font=("Georgia", 15, "bold"), bg="#0d0d1e", fg=WHITE
                     ).place(relx=0.5, rely=0.38, anchor="center")
            tk.Label(ph, text=concierto["lugar"],
                     font=("Courier", 8), bg="#0d0d1e", fg=GRAY
                     ).place(relx=0.5, rely=0.68, anchor="center")

        tk.Label(self.cont, text=concierto["nombre"],
                 font=("Georgia", 13, "bold"), bg=BG_DARK, fg=WHITE).pack(pady=(12, 1))
        tk.Label(self.cont,
                 text=f"📅 {concierto['fecha_concierto']}  ·  📍 {concierto['lugar']}",
                 font=("Courier", 8), bg=BG_DARK, fg=GRAY).pack()

        # Estado del audio
        wav_path = os.path.join(AUDIO_DIR, f"concierto_{concierto['id']}.wav")
        if AUDIO_OK and os.path.exists(wav_path):
            tk.Label(self.cont, text="🎵 Reproduciendo música del artista...",
                     font=("Courier", 8, "italic"), bg=BG_DARK, fg=GREEN).pack(pady=(2, 0))
        else:
            tk.Label(self.cont,
                     text=f"🎵 Sin audio · agrega assets/audio/concierto_{concierto['id']}.wav",
                     font=("Courier", 7, "italic"), bg=BG_DARK, fg=GRAY2).pack(pady=(2, 0))

        self._sep(self.cont, GRAY2)

        # Contador regresivo
        apertura = datetime.strptime(concierto["apertura_preventa"], "%Y-%m-%d %H:%M:%S")
        cnt_frm = tk.Frame(self.cont, bg=BG_INPUT,
                           highlightbackground=GRAY2, highlightthickness=1)
        cnt_frm.pack(padx=50, fill="x")
        tk.Label(cnt_frm, text="APERTURA DE PREVENTA EN:",
                 font=("Courier", 8), bg=BG_INPUT, fg=GRAY).pack(pady=(8, 0))
        self.lbl_contador = tk.Label(cnt_frm, text="--:--:--",
                                     font=("Courier", 28, "bold"),
                                     bg=BG_INPUT, fg=ACCENT2)
        self.lbl_contador.pack(pady=(0, 8))

        # Posición
        pos_frm = tk.Frame(self.cont, bg=BG_PANEL,
                           highlightbackground=ACCENT, highlightthickness=1)
        pos_frm.pack(padx=50, fill="x", pady=(10, 0))
        tk.Label(pos_frm, text="TU POSICIÓN EN LA FILA",
                 font=("Courier", 8), bg=BG_PANEL, fg=GRAY).pack(pady=(10, 0))
        self.lbl_pos = tk.Label(pos_frm, text=f"# {reg.posicion}",
                                font=("Courier", 38, "bold"), bg=BG_PANEL, fg=ACCENT)
        self.lbl_pos.pack()
        tk.Label(pos_frm,
                 text="Mantente en la fila. Al abrir la preventa podrás comprar\nen el orden en que llegaste.",
                 font=("Courier", 7, "italic"), bg=BG_PANEL, fg=GRAY,
                 justify="center").pack(pady=(3, 10))

        # Lista primeros
        tk.Label(self.cont, text="PRIMEROS EN LA FILA:",
                 font=("Courier", 8), bg=BG_DARK, fg=GRAY
                 ).pack(anchor="w", padx=50, pady=(10, 2))
        self.frm_lista = tk.Frame(self.cont, bg=BG_DARK)
        self.frm_lista.pack(fill="x", padx=50)

        # Botones
        bfrm = tk.Frame(self.cont, bg=BG_DARK)
        bfrm.pack(fill="x", padx=50, pady=12)
        tk.Button(bfrm, text="✖  ABANDONAR LA FILA",
                  command=lambda: self.salir_fila(concierto),
                  bg="#5a1010", fg="#ff6b6b",
                  font=("Courier", 10, "bold"), relief="flat",
                  cursor="hand2", pady=8).pack(fill="x", pady=(0, 5))
        tk.Button(bfrm, text="Cambiar de usuario", command=self.ir_registro,
                  bg=BG_PANEL, fg=GRAY, font=("Courier", 8), relief="flat"
                  ).pack(fill="x")

        self._concierto_activo = concierto
        self._refrescar()

    def _refrescar(self):
        reg = self.back.sesion["registro"]
        con = self._concierto_activo
        if not reg or not con:
            return
        apertura = datetime.strptime(con["apertura_preventa"], "%Y-%m-%d %H:%M:%S")
        try:
            self.lbl_pos.config(text=f"# {reg.posicion}")
            diff = apertura - datetime.now()
            if diff.total_seconds() > 0:
                h = int(diff.total_seconds()//3600)
                m = int((diff.total_seconds()%3600)//60)
                s = int(diff.total_seconds()%60)
                self.lbl_contador.config(text=f"{h:02d}:{m:02d}:{s:02d}", fg=ACCENT2)
            else:
                self.lbl_contador.config(text="¡COMPRA AHORA!", fg=GREEN)

            for w in self.frm_lista.winfo_children():
                w.destroy()
            for s in con["fila"].lista()[:5]:
                es_yo = (s.id_registro == reg.id_registro)
                row = tk.Frame(self.frm_lista,
                               bg=ACCENT if es_yo else BG_CARD,
                               highlightbackground=ACCENT if es_yo else GRAY2,
                               highlightthickness=1)
                row.pack(fill="x", pady=1)
                prefijo = "★ TÚ " if es_yo else f"  #{s.posicion}"
                tk.Label(row,
                         text=f"{prefijo}  {s.usuario.nombre}",
                         bg=ACCENT if es_yo else BG_CARD,
                         fg=WHITE, anchor="w",
                         font=("Courier", 9, "bold" if es_yo else "normal")
                         ).pack(fill="x", padx=10, ipady=4)
        except tk.TclError:
            return
        self._loop = self.after(1000, self._refrescar)

    def salir_fila(self, concierto):
        if messagebox.askyesno("Confirmar",
                               "¿Saldrás de la fila de interés?\nPerderás tu lugar actual."):
            concierto["fila"].salir(self.back.sesion["registro"].id_registro)
            self.back.sesion["registro"] = None
            self.ir_conciertos()

if __name__ == "__main__":
    app = App()
    app.mainloop()
