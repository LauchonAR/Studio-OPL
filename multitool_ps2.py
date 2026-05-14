import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk
from PIL import Image, ImageTk, ImageDraw
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pyperclip
import shutil
import threading
import json
from datetime import datetime

# Configurar tema oscuro
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ====================== CLASE PARA TOOLTIP ======================
class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind('<Enter>', self.show_tip)
        widget.bind('<Leave>', self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window or not self.text:
            return
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                         background="#ffffe0", relief=tk.SOLID, borderwidth=1,
                         font=("Arial", 9))
        label.pack()

    def hide_tip(self, event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None

# ====================== HERRAMIENTA 1: BOX 3D ======================
class Box3DTool(ctk.CTkFrame):
    def __init__(self, parent, output_dir):
        super().__init__(parent)
        self.output_dir = output_dir
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.template_path = os.path.join(base_dir, "caja ps2_2.png")
        if not os.path.exists(self.template_path):
            messagebox.showwarning("Advertencia", "No se encontró el template 'caja ps2_2.png'.\nLa herramienta Box 3D no funcionará correctamente.")
            self.template_path = None

        self.front_points = [(12, 8), (133, 18), (134, 190), (11, 195)]
        self.cover_path = None
        self.result_img = None
        self.create_widgets()

    def create_widgets(self):
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        left = ctk.CTkFrame(main_frame)
        left.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        ctk.CTkLabel(left, text="📁 Seleccionar carátula (140x200)", font=("Arial", 12, "bold")).pack(pady=5)
        self.btn_cargar = ctk.CTkButton(left, text="Cargar imagen", command=self.load_cover)
        self.btn_cargar.pack(pady=5)
        ToolTip(self.btn_cargar, "Selecciona una imagen PNG o JPG de 140x200 píxeles.")
        self.preview_cover = ctk.CTkLabel(left, text="Vista previa", width=200, height=280, fg_color="#333", corner_radius=10)
        self.preview_cover.pack(pady=10)

        ctk.CTkLabel(left, text="Carpeta de destino:").pack(pady=(10,0))
        self.output_entry = ctk.CTkEntry(left, width=250)
        self.output_entry.insert(0, self.output_dir)
        self.output_entry.pack(pady=2)
        btn_output = ctk.CTkButton(left, text="Examinar", command=self.select_output_folder)
        btn_output.pack(pady=2)
        ToolTip(btn_output, "Elige dónde guardar las cajas 3D generadas.")
        self.btn_batch = ctk.CTkButton(left, text="📁 Procesar lote", command=self.batch_process, fg_color="#2196F3")
        self.btn_batch.pack(pady=5)
        ToolTip(self.btn_batch, "Selecciona múltiples carátulas y genera todas las cajas 3D a la vez.")
        # Botón Tutorial
        ctk.CTkButton(left, text="📘 Tutorial", command=self.mostrar_tutorial, width=100).pack(pady=5)

        right = ctk.CTkFrame(main_frame)
        right.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        ctk.CTkLabel(right, text="🖼️ Caja 3D generada", font=("Arial", 12, "bold")).pack(pady=5)
        self.preview_box = ctk.CTkLabel(right, text="Esperando imagen...", width=300, height=400, fg_color="#333", corner_radius=10)
        self.preview_box.pack(pady=10)
        self.btn_save = ctk.CTkButton(right, text="💾 Guardar caja", command=self.save_box, fg_color="#4CAF50")
        self.btn_save.pack(pady=5)
        ToolTip(self.btn_save, "Guarda la caja 3D actual en la carpeta seleccionada.")

    def select_output_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_dir = folder
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, folder)

    def load_cover(self):
        path = filedialog.askopenfilename(filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if path:
            self.cover_path = path
            self.show_preview(path, self.preview_cover, 140, 200)
            self.generate_box()

    def show_preview(self, img_path, label, width, height):
        img = Image.open(img_path)
        img.thumbnail((width, height), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        label.configure(image=photo, text="")
        label.image = photo

    def find_coeffs(self, pa, pb):
        matrix = []
        for p1, p2 in zip(pa, pb):
            matrix.append([p2[0], p2[1], 1, 0, 0, 0, -p1[0]*p2[0], -p1[0]*p2[1]])
            matrix.append([0, 0, 0, p2[0], p2[1], 1, -p1[1]*p2[0], -p1[1]*p2[1]])
        A = np.array(matrix, dtype=float)
        B = np.array(pa).reshape(8)
        res = np.linalg.lstsq(A, B, rcond=None)[0]
        return res

    def generate_box(self):
        if not self.cover_path or not self.template_path:
            return
        try:
            template = Image.open(self.template_path).convert("RGBA")
            cover = Image.open(self.cover_path).convert("RGBA")
            cover = cover.resize((140, 200), Image.Resampling.LANCZOS)
            src = [(0, 0), (140, 0), (140, 200), (0, 200)]
            coeffs = self.find_coeffs(src, self.front_points)
            transformed = cover.transform(template.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)
            mask = Image.new("L", template.size, 0)
            draw = ImageDraw.Draw(mask)
            draw.polygon(self.front_points, fill=255)
            transformed.putalpha(mask)
            self.result_img = Image.alpha_composite(template, transformed)
            preview = self.result_img.copy()
            preview.thumbnail((300, 400), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(preview)
            self.preview_box.configure(image=photo, text="")
            self.preview_box.image = photo
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar la caja:\n{e}")

    def save_box(self):
        if self.result_img is None:
            messagebox.showwarning("Advertencia", "Primero carga una carátula.")
            return
        out_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if out_path:
            self.result_img.save(out_path)
            messagebox.showinfo("Éxito", f"Caja guardada en:\n{out_path}")

    def batch_process(self):
        files = filedialog.askopenfilenames(filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if not files:
            return
        out_dir = self.output_entry.get()
        if not out_dir:
            out_dir = self.output_dir
        total = len(files)
        ok = 0
        for file_path in files:
            try:
                template = Image.open(self.template_path).convert("RGBA")
                cover = Image.open(file_path).convert("RGBA")
                cover = cover.resize((140, 200), Image.Resampling.LANCZOS)
                src = [(0, 0), (140, 0), (140, 200), (0, 200)]
                coeffs = self.find_coeffs(src, self.front_points)
                transformed = cover.transform(template.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)
                mask = Image.new("L", template.size, 0)
                draw = ImageDraw.Draw(mask)
                draw.polygon(self.front_points, fill=255)
                transformed.putalpha(mask)
                result = Image.alpha_composite(template, transformed)
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                out_path = os.path.join(out_dir, f"{base_name}_box.png")
                result.save(out_path)
                ok += 1
            except:
                pass
        messagebox.showinfo("Lote completado", f"Procesados: {total}\nExitosos: {ok}\nErrores: {total - ok}")

    def mostrar_tutorial(self):
        # Asegurar que los tutoriales existan
        if hasattr(self.master, "crear_tutoriales"):
            self.master.crear_tutoriales()
        tut_path = os.path.join(os.getcwd(), "tutoriales", "Box3D.txt")
        if os.path.exists(tut_path):
            os.startfile(tut_path)
        else:
            messagebox.showinfo("Tutorial", "No se encontró el tutorial. Asegúrate de tener la carpeta 'tutoriales'.")

# ====================== HERRAMIENTA 2: GENERADOR DE ARTS ======================
class ArtsTool(ctk.CTkFrame):
    def __init__(self, parent, output_dir):
        super().__init__(parent)
        self.output_dir = output_dir
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.templates_dir = os.path.join(base_dir, "templates")
        os.makedirs(self.templates_dir, exist_ok=True)

        self.tipos = [
            {"nombre": "caratula", "etiqueta": "📘 CARÁTULA", "size": (140, 200), "template": "caratula_template.png", "preview_size": (100, 140)},
            {"nombre": "disco", "etiqueta": "💿 DISCO", "size": (128, 128), "template": "disco_template.png", "preview_size": (90, 90)},
            {"nombre": "fondo", "etiqueta": "🖼️ FONDO", "size": (640, 480), "template": "fondo_template.png", "preview_size": (140, 100)},
            {"nombre": "screen", "etiqueta": "📺 SCREEN", "size": (250, 188), "template": "screen_template.png", "preview_size": (120, 90)},
            {"nombre": "logo", "etiqueta": "🔷 LOGO", "size": (300, 125), "template": "logo_template.png", "preview_size": (120, 50)},
        ]

        self.rutas = {}
        self.vars_check = {}
        self.preview_labels = {}
        self.create_widgets()

    def create_widgets(self):
        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        for i, t in enumerate(self.tipos):
            row = i // 3
            col = i % 3
            frame = self.create_tipo_frame(main, t)
            frame.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
            for j in range(3):
                main.columnconfigure(j, weight=1)

        bottom = ctk.CTkFrame(self)
        bottom.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(bottom, text="Carpeta destino:").pack(side="left", padx=5)
        self.output_entry = ctk.CTkEntry(bottom, width=250)
        self.output_entry.insert(0, self.output_dir)
        self.output_entry.pack(side="left", padx=5)
        btn_out = ctk.CTkButton(bottom, text="Examinar", command=self.select_output)
        btn_out.pack(side="left", padx=5)
        ToolTip(btn_out, "Carpeta donde se guardarán las imágenes generadas.")
        self.btn_generate = ctk.CTkButton(bottom, text="🔄 GENERAR SELECCIONADOS", command=self.generate_selected, fg_color="#27ae60")
        self.btn_generate.pack(side="left", padx=10)
        ToolTip(self.btn_generate, "Genera todos los tipos que tienen imagen cargada y están marcados.")
        # Botón Tutorial
        ctk.CTkButton(bottom, text="📘 Tutorial", command=self.mostrar_tutorial, width=100).pack(side="left", padx=10)
        self.status_label = ctk.CTkLabel(bottom, text="")
        self.status_label.pack(side="left", padx=10)

    def create_tipo_frame(self, parent, tipo):
        frame = ctk.CTkFrame(parent, border_width=2, border_color="gray")
        top = ctk.CTkFrame(frame)
        top.pack(fill="x", padx=5, pady=2)
        var = tk.BooleanVar(value=True)
        self.vars_check[tipo["nombre"]] = var
        chk = ctk.CTkCheckBox(top, text=tipo["etiqueta"], variable=var)
        chk.pack(side="left")
        ToolTip(chk, f"Habilita o deshabilita la generación de {tipo['etiqueta']}.")
        btn_gen = ctk.CTkButton(top, text="Generar", command=lambda: self.generate_one(tipo["nombre"]), width=80, fg_color="#2980b9")
        btn_gen.pack(side="right")
        ToolTip(btn_gen, f"Genera {tipo['etiqueta']} con la imagen seleccionada.")
        preview = ctk.CTkLabel(frame, text="Vista previa", width=tipo["preview_size"][0], height=tipo["preview_size"][1], fg_color="#333", corner_radius=5)
        preview.pack(pady=5)
        self.preview_labels[tipo["nombre"]] = preview
        entry = ctk.CTkEntry(frame, state="normal")
        entry.pack(fill="x", padx=5, pady=2)
        self.rutas[tipo["nombre"]] = entry
        btn_sel = ctk.CTkButton(frame, text="Seleccionar", command=lambda: self.select_image(tipo["nombre"]))
        btn_sel.pack(pady=2)
        ToolTip(btn_sel, f"Selecciona una imagen para {tipo['etiqueta']}.")
        return frame

    def select_image(self, nombre):
        path = filedialog.askopenfilename(filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if path:
            entry = self.rutas[nombre]
            entry.delete(0, tk.END)
            entry.insert(0, path)
            self.update_preview(nombre, path)

    def update_preview(self, nombre, img_path):
        tipo = next(t for t in self.tipos if t["nombre"] == nombre)
        try:
            img = Image.open(img_path).resize(tipo["size"], Image.Resampling.LANCZOS).convert("RGBA")
            temp_path = os.path.join(self.templates_dir, tipo["template"])
            if os.path.exists(temp_path):
                template = Image.open(temp_path).convert("RGBA")
                img = Image.alpha_composite(img, template)
            img.thumbnail((tipo["preview_size"][0], tipo["preview_size"][1]), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.preview_labels[nombre].configure(image=photo, text="")
            self.preview_labels[nombre].image = photo
        except Exception as e:
            self.preview_labels[nombre].configure(text="Error", image="")

    def generate_one(self, nombre):
        ruta = self.rutas[nombre].get()
        if not ruta:
            messagebox.showwarning("Falta imagen", f"No has seleccionado una imagen para {nombre}.")
            return
        tipo = next(t for t in self.tipos if t["nombre"] == nombre)
        try:
            img = Image.open(ruta).resize(tipo["size"], Image.Resampling.LANCZOS).convert("RGBA")
            if nombre == "disco":
                mask = Image.new("L", tipo["size"], 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0, tipo["size"][0], tipo["size"][1]), fill=255)
                agujero = int(tipo["size"][0] * 0.18)
                centro = tipo["size"][0] // 2
                draw.ellipse((centro - agujero//2, centro - agujero//2, centro + agujero//2, centro + agujero//2), fill=0)
                img.putalpha(mask)
                aro = Image.new("RGBA", tipo["size"], (0,0,0,0))
                draw_aro = ImageDraw.Draw(aro)
                draw_aro.ellipse((centro - agujero//2 - 4, centro - agujero//2 - 4, centro + agujero//2 + 4, centro + agujero//2 + 4), outline=(200,200,200,180), width=2)
                img = Image.alpha_composite(img, aro)
            temp_path = os.path.join(self.templates_dir, tipo["template"])
            if os.path.exists(temp_path):
                template = Image.open(temp_path).convert("RGBA")
                img = Image.alpha_composite(img, template)
            out_name = f"{os.path.splitext(os.path.basename(ruta))[0]}_{nombre}.png"
            out_path = os.path.join(self.output_dir, out_name)
            img.save(out_path)
            messagebox.showinfo("Éxito", f"{tipo['etiqueta']} guardado en:\n{out_path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def generate_selected(self):
        self.output_dir = self.output_entry.get()
        if not self.output_dir:
            self.output_dir = os.getcwd()
        selected = [t for t in self.tipos if self.vars_check[t["nombre"]].get() and self.rutas[t["nombre"]].get()]
        if not selected:
            messagebox.showwarning("Nada seleccionado", "No hay ningún tipo con imagen cargada y marcado.")
            return
        ok = 0
        for t in selected:
            try:
                self.generate_one(t["nombre"])
                ok += 1
            except:
                pass
        messagebox.showinfo("Proceso completado", f"Generados {ok} de {len(selected)}.")

    def select_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_dir = folder
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, folder)

    def mostrar_tutorial(self):
        if hasattr(self.master, "crear_tutoriales"):
            self.master.crear_tutoriales()
        tut_path = os.path.join(os.getcwd(), "tutoriales", "Arts.txt")
        if os.path.exists(tut_path):
            os.startfile(tut_path)
        else:
            messagebox.showinfo("Tutorial", "No se encontró el tutorial. Asegúrate de tener la carpeta 'tutoriales'.")

# ====================== HERRAMIENTA 3: THEME EDITOR ======================
class ThemeTool(ctk.CTkFrame):
    def __init__(self, parent, output_dir):
        super().__init__(parent)
        self.output_dir = output_dir
        self.modified = False

        # Datos del tema
        self.nombre_tema = tk.StringVar(value="oscar26")
        self.autor = tk.StringVar(value="Lauchon")
        self.fecha = tk.StringVar(value=datetime.now().strftime('%d-%m-%y'))
        self.font1 = tk.StringVar(value="1.ttf")
        self.font2 = tk.StringVar(value="2.ttf")
        self.font3 = tk.StringVar(value="3.ttf")
        self.default_font = tk.StringVar(value="3.ttf")

        # Colores globales
        self.bg_color = tk.StringVar(value="#000000")
        self.text_color = tk.StringVar(value="#FFFFFF")
        self.sel_text_color = tk.StringVar(value="#FFAA00")

        # Imágenes
        self.background_path = None
        self.design_path = None
        self.bg_image = None
        self.design_image = None
        self.bg_tk = None
        self.design_tk = None
        self.canvas_image_id = None
        self.canvas_design_id = None

        # Elementos fijos
        self.elementos_fijos = {
            "main0": {"type": "Background", "pattern": "BG", "default": "background", "activo": True},
            "main1": {"type": "StaticImage", "default": "design", "aligned": "0", "scaled": "0", "width": "DIM_INF", "height": "DIM_INF", "activo": True}
        }

        # Elementos editables
        self.elementos = {
            "main2": {"type": "MenuIcon", "x": "563", "y": "413", "width": "51", "height": "47", "scaled": "0", "activo": True, "color_tipo": "#FFA500", "nombre_legible": "MenuIcon"},
            "main3": {"type": "ItemCover", "pattern": "COV", "x": "434", "y": "40", "width": "150", "height": "192", "aligned": "0", "scaled": "1", "activo": True, "color_tipo": "#3399FF", "nombre_legible": "Cover (COV)"},
            "main4": {"type": "ItemCover", "pattern": "SCR", "x": "396", "y": "263", "width": "220", "height": "129", "aligned": "0", "scaled": "1", "activo": True, "color_tipo": "#33CC66", "nombre_legible": "Screenshot (SCR)"},
            "main5": {"type": "ItemCover", "pattern": "LGO", "x": "32", "y": "24", "width": "135", "height": "40", "aligned": "0", "scaled": "1", "activo": True, "color_tipo": "#CC66FF", "nombre_legible": "Logo (LGO)"},
            "main6": {"type": "ItemCover", "pattern": "ICO", "x": "563", "y": "413", "width": "51", "height": "47", "aligned": "0", "scaled": "1", "activo": True, "color_tipo": "#FFA500", "nombre_legible": "Icono (ICO)"},
            "main7": {"type": "ItemsList", "x": "29", "y": "89", "width": "186", "height": "326", "aligned": "0", "color": "#FFFFFF", "activo": True, "color_tipo": "#FF6699", "nombre_legible": "ItemsList"},
            "main8": {"type": "HintText", "x": "50", "y": "420", "width": "250", "height": "25", "aligned": "0", "color": "#FFFFFF", "activo": True, "color_tipo": "#FFCC00", "nombre_legible": "HintText"},
        }
        for i in range(9, 16):
            self.elementos[f"main{i}"] = {"type": "StaticImage", "default": "", "x": "100", "y": "100", "width": "100", "height": "100", "aligned": "0", "scaled": "1", "activo": False, "color_tipo": "#AAAAAA", "nombre_legible": f"StaticImage{i}"}

        # Elementos de info
        self.elementos_info = {
            "mainINF0": {"type": "InfoBackground", "default": "infobg", "activo": True, "color_tipo": "#FFCCCC", "nombre_legible": "InfoBackground"},
            "mainINF1": {"type": "InfoCover", "pattern": "COV", "x": "50", "y": "50", "width": "231", "height": "331", "aligned": "0", "scaled": "1", "activo": True, "color_tipo": "#FF8888", "nombre_legible": "InfoCover"},
            "mainINF2": {"type": "InfoTitle", "x": "300", "y": "80", "width": "400", "height": "30", "aligned": "0", "color": "#FFFFFF", "activo": True, "color_tipo": "#88FF88", "nombre_legible": "InfoTitle"},
            "mainINF3": {"type": "InfoDetails", "x": "300", "y": "120", "width": "400", "height": "200", "aligned": "0", "color": "#FFFFFF", "activo": True, "color_tipo": "#8888FF", "nombre_legible": "InfoDetails"},
        }
        for i in range(4, 6):
            self.elementos_info[f"mainINF{i}"] = {"type": "StaticImage", "default": "", "x": "100", "y": "100", "width": "100", "height": "100", "aligned": "0", "scaled": "1", "activo": False, "color_tipo": "#AAAAAA", "nombre_legible": f"InfoExtra{i}"}

        self.current_element = tk.StringVar(value="main3")
        self.current_screen = tk.StringVar(value="main")
        self.widgets = {}
        self.rect_ids = {}
        self.drag_data = {}

        self.crear_interfaz()
        self.actualizar_todos_los_rectangulos()

    def crear_interfaz(self):
        # Barra de herramientas con botones
        toolbar = ctk.CTkFrame(self, height=40)
        toolbar.pack(fill="x", padx=5, pady=2)
        ctk.CTkButton(toolbar, text="Cargar fondo", command=self.cargar_background, width=100).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Cargar diseño", command=self.cargar_design, width=100).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Guardar proyecto", command=self.guardar_proyecto, width=100).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Cargar proyecto", command=self.cargar_proyecto, width=100).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Exportar tema", command=self.exportar_tema, width=100).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Generar CFG", command=self.generar_cfg, width=100).pack(side="left", padx=2)
        # Botón Tutorial
        ctk.CTkButton(toolbar, text="📘 Tutorial", command=self.mostrar_tutorial, width=100).pack(side="left", padx=2)

        # Panel principal
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        left_frame = ttk.Frame(paned, width=400)
        paned.add(left_frame, weight=1)
        right_frame = ttk.Frame(paned)
        paned.add(right_frame, weight=3)

        # Panel izquierdo con pestañas
        notebook = ttk.Notebook(left_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        tab_general = ttk.Frame(notebook)
        notebook.add(tab_general, text="General")
        self.crear_tab_general(tab_general)

        tab_elementos = ttk.Frame(notebook)
        notebook.add(tab_elementos, text="Elementos")
        self.crear_tab_elementos(tab_elementos)

        tab_info = ttk.Frame(notebook)
        notebook.add(tab_info, text="Info Screen")
        self.crear_tab_info(tab_info)

        # Canvas derecho
        self.canvas = tk.Canvas(right_frame, bg="gray", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        h_scroll = ttk.Scrollbar(right_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        v_scroll = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        self.canvas.bind("<Motion>", self.on_canvas_motion)

    def mostrar_tutorial(self):
        if hasattr(self.master, "crear_tutoriales"):
            self.master.crear_tutoriales()
        tut_path = os.path.join(os.getcwd(), "tutoriales", "ThemeEditor.txt")
        if os.path.exists(tut_path):
            os.startfile(tut_path)
        else:
            messagebox.showinfo("Tutorial", "No se encontró el tutorial. Asegúrate de tener la carpeta 'tutoriales'.")

    def crear_tab_general(self, parent):
        frame = ttk.Frame(parent, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Nombre del tema:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(frame, textvariable=self.nombre_tema, width=30).grid(row=0, column=1, padx=5)
        ttk.Label(frame, text="Autor:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(frame, textvariable=self.autor, width=30).grid(row=1, column=1, padx=5)
        ttk.Label(frame, text="Fecha:").grid(row=2, column=0, sticky=tk.W, pady=2)
        ttk.Entry(frame, textvariable=self.fecha, width=15).grid(row=2, column=1, sticky=tk.W, padx=5)

        colores_frame = ttk.LabelFrame(frame, text="Colores globales", padding=5)
        colores_frame.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=10)
        self.crear_fila_color(colores_frame, "bg_color:", self.bg_color, 0)
        self.crear_fila_color(colores_frame, "text_color:", self.text_color, 1)
        self.crear_fila_color(colores_frame, "sel_text_color:", self.sel_text_color, 2)

        fuentes_frame = ttk.LabelFrame(frame, text="Fuentes (archivos .ttf)", padding=5)
        fuentes_frame.grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=10)
        self.crear_fila_fuente(fuentes_frame, "default_font:", self.default_font, 0)
        self.crear_fila_fuente(fuentes_frame, "font1:", self.font1, 1)
        self.crear_fila_fuente(fuentes_frame, "font2:", self.font2, 2)
        self.crear_fila_fuente(fuentes_frame, "font3:", self.font3, 3)

    def crear_fila_color(self, parent, label, var, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W)
        btn = tk.Button(parent, bg=var.get(), width=4, command=lambda: self.pick_color(var, btn))
        btn.grid(row=row, column=1, padx=5)
        ttk.Entry(parent, textvariable=var, width=10).grid(row=row, column=2, padx=5)

    def pick_color(self, var, btn):
        color = colorchooser.askcolor(initialcolor=var.get())
        if color[1]:
            var.set(color[1])
            btn.config(bg=color[1])
            self.marcar_modificado()

    def crear_fila_fuente(self, parent, label, var, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W)
        ttk.Entry(parent, textvariable=var, width=20).grid(row=row, column=1, padx=5)
        btn = ttk.Button(parent, text="📂", command=lambda: self.seleccionar_fuente(var))
        btn.grid(row=row, column=2, padx=2)

    def seleccionar_fuente(self, var):
        archivo = filedialog.askopenfilename(title="Seleccionar fuente TrueType", filetypes=[("Fuentes", "*.ttf")])
        if archivo:
            var.set(os.path.basename(archivo))
            self.marcar_modificado()

    def crear_tab_elementos(self, parent):
        frame = ttk.Frame(parent, padding=5)
        frame.pack(fill=tk.BOTH, expand=True)

        elem_frame = ttk.Frame(frame)
        elem_frame.pack(fill=tk.X, pady=5)
        ttk.Label(elem_frame, text="Elemento:").pack(side=tk.LEFT)
        self.combo = ttk.Combobox(elem_frame, textvariable=self.current_element, values=list(self.elementos.keys()), state="readonly")
        self.combo.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.combo.bind("<<ComboboxSelected>>", self.on_elemento_seleccionado)
        self.activo_var = tk.BooleanVar()
        ttk.Checkbutton(elem_frame, text="Activo", variable=self.activo_var, command=self.toggle_activo).pack(side=tk.LEFT, padx=10)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="Centrar en canvas", command=self.centrar_elemento).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Duplicar elemento", command=self.duplicar_elemento).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Agregar elemento", command=self.agregar_elemento).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Eliminar", command=self.eliminar_elemento).pack(side=tk.LEFT, padx=2)

        campos_frame = ttk.LabelFrame(frame, text="Atributos", padding=5)
        campos_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        canvas_campos = tk.Canvas(campos_frame)
        scrollbar = ttk.Scrollbar(campos_frame, orient=tk.VERTICAL, command=canvas_campos.yview)
        scrollable_frame = ttk.Frame(canvas_campos)
        scrollable_frame.bind("<Configure>", lambda e: canvas_campos.configure(scrollregion=canvas_campos.bbox("all")))
        canvas_campos.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas_campos.configure(yscrollcommand=scrollbar.set)
        canvas_campos.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.atributos_frame = scrollable_frame
        self.campos_widgets = {}

    def crear_tab_info(self, parent):
        frame = ttk.Frame(parent, padding=5)
        frame.pack(fill=tk.BOTH, expand=True)

        screen_frame = ttk.Frame(frame)
        screen_frame.pack(fill=tk.X, pady=5)
        ttk.Label(screen_frame, text="Pantalla a editar:").pack(side=tk.LEFT)
        self.screen_combo = ttk.Combobox(screen_frame, textvariable=self.current_screen, values=["main", "info"], state="readonly")
        self.screen_combo.pack(side=tk.LEFT, padx=5)
        self.screen_combo.bind("<<ComboboxSelected>>", self.cambiar_pantalla)

        self.info_label = ttk.Label(frame, text="Editando pantalla PRINCIPAL", font=("Arial", 10, "bold"))
        self.info_label.pack(pady=5)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="Agregar elemento INFO", command=self.agregar_elemento_info).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Eliminar elemento INFO", command=self.eliminar_elemento_info).pack(side=tk.LEFT, padx=2)

    def cambiar_pantalla(self, event=None):
        self.borrar_todos_rectangulos()
        self.actualizar_combo_segun_pantalla()
        if self.current_screen.get() == "main":
            self.info_label.config(text="Editando pantalla PRINCIPAL")
            if self.elementos:
                self.current_element.set(list(self.elementos.keys())[0])
        else:
            self.info_label.config(text="Editando pantalla INFO")
            if self.elementos_info:
                self.current_element.set(list(self.elementos_info.keys())[0])
        self.actualizar_todos_los_rectangulos()
        self.actualizar_campos_elemento()
        self.resaltar_rectangulo_seleccionado()

    def marcar_modificado(self, *args):
        self.modified = True

    def actualizar_combo_segun_pantalla(self):
        if self.current_screen.get() == "main":
            self.combo['values'] = list(self.elementos.keys())
        else:
            self.combo['values'] = list(self.elementos_info.keys())

    def on_elemento_seleccionado(self, event=None):
        self.actualizar_campos_elemento()
        self.resaltar_rectangulo_seleccionado()

    def toggle_activo(self):
        nombre = self.current_element.get()
        d = self.obtener_diccionario_actual()
        d[nombre]["activo"] = self.activo_var.get()
        if d[nombre]["activo"]:
            self.actualizar_rectangulo(nombre, is_info=(self.current_screen.get()=="info"))
        else:
            self.borrar_rectangulo(nombre)
        self.marcar_modificado()

    def centrar_elemento(self):
        nombre = self.current_element.get()
        d = self.obtener_diccionario_actual()
        if nombre not in d:
            return
        if not self.bg_image:
            canvas_w = 1024
            canvas_h = 768
        else:
            canvas_w = self.bg_image.width
            canvas_h = self.bg_image.height
        w = int(float(d[nombre].get("width", 100)))
        h = int(float(d[nombre].get("height", 100)))
        new_x = (canvas_w - w) // 2
        new_y = (canvas_h - h) // 2
        d[nombre]["x"] = str(new_x)
        d[nombre]["y"] = str(new_y)
        self.actualizar_rectangulo(nombre, is_info=(self.current_screen.get()=="info"))
        self.actualizar_campos_elemento()
        self.marcar_modificado()

    def duplicar_elemento(self):
        nombre = self.current_element.get()
        d = self.obtener_diccionario_actual()
        if nombre not in d:
            return
        base = nombre[:4]
        if base == "main":
            nums = [int(k[4:]) for k in d.keys() if k.startswith("main") and k[4:].isdigit()]
            next_num = max(nums) + 1 if nums else 2
            nuevo_nombre = f"main{next_num}"
        else:
            nums = [int(k[7:]) for k in d.keys() if k.startswith("mainINF") and k[7:].isdigit()]
            next_num = max(nums) + 1 if nums else 0
            nuevo_nombre = f"mainINF{next_num}"
        nuevos_datos = d[nombre].copy()
        nuevos_datos["x"] = str(int(float(nuevos_datos.get("x", 0))) + 20)
        nuevos_datos["y"] = str(int(float(nuevos_datos.get("y", 0))) + 20)
        nuevos_datos["activo"] = True
        nuevos_datos["nombre_legible"] = f"{nuevos_datos['type']}_{next_num}"
        d[nuevo_nombre] = nuevos_datos
        self.actualizar_combo_segun_pantalla()
        self.current_element.set(nuevo_nombre)
        self.actualizar_campos_elemento()
        self.actualizar_rectangulo(nuevo_nombre, is_info=(self.current_screen.get()=="info"))
        self.levantar_rectangulos()
        self.marcar_modificado()

    def agregar_elemento(self):
        dialog = tk.Toplevel(self.master)
        dialog.title("Agregar nuevo elemento")
        dialog.geometry("400x500")
        dialog.transient(self.master)
        dialog.grab_set()

        tipo_var = tk.StringVar(value="StaticImage")
        pattern_var = tk.StringVar(value="")
        ancho_var = tk.StringVar(value="100")
        alto_var = tk.StringVar(value="100")
        x_var = tk.StringVar(value="200")
        y_var = tk.StringVar(value="200")

        tipos = ["StaticImage", "ItemCover", "GameImage", "HintText", "ItemsList", "ItemText", "MenuIcon", "GameTitle", "GameInfo", "AttributeImage"]
        ttk.Label(dialog, text="Tipo:").pack(pady=5)
        combo_tipo = ttk.Combobox(dialog, textvariable=tipo_var, values=tipos, state="readonly")
        combo_tipo.pack()

        pattern_frame = ttk.Frame(dialog)
        ttk.Label(pattern_frame, text="Pattern (COV, SCR, LGO, ICO, etc.):").pack(anchor=tk.W)
        pattern_entry = ttk.Entry(pattern_frame, textvariable=pattern_var, width=20)
        pattern_entry.pack(fill=tk.X)

        attr_frame = ttk.Frame(dialog)
        ttk.Label(attr_frame, text="Atributo (Players, Media, etc):").pack(anchor=tk.W)
        attr_var = tk.StringVar(value="Players")
        attr_combo = ttk.Combobox(attr_frame, textvariable=attr_var, values=["Players", "Media", "Scan", "Parental", "Rating", "Aspect"], state="readonly")
        attr_combo.pack(fill=tk.X)

        def actualizar_extra(*args):
            pattern_frame.pack_forget()
            attr_frame.pack_forget()
            if tipo_var.get() in ("ItemCover", "GameImage"):
                pattern_frame.pack(fill=tk.X, pady=5)
            if tipo_var.get() == "AttributeImage":
                attr_frame.pack(fill=tk.X, pady=5)
        tipo_var.trace('w', actualizar_extra)
        actualizar_extra()

        ttk.Label(dialog, text="Ancho:").pack(pady=5)
        ttk.Entry(dialog, textvariable=ancho_var).pack()
        ttk.Label(dialog, text="Alto:").pack(pady=5)
        ttk.Entry(dialog, textvariable=alto_var).pack()
        ttk.Label(dialog, text="X:").pack(pady=5)
        ttk.Entry(dialog, textvariable=x_var).pack()
        ttk.Label(dialog, text="Y:").pack(pady=5)
        ttk.Entry(dialog, textvariable=y_var).pack()

        def aceptar():
            tipo = tipo_var.get()
            pattern = pattern_var.get()
            w = ancho_var.get()
            h = alto_var.get()
            x = x_var.get()
            y = y_var.get()
            nums = [int(k[4:]) for k in self.elementos.keys() if k.startswith("main") and k[4:].isdigit()]
            next_num = max(nums) + 1 if nums else 2
            nombre = f"main{next_num}"
            nuevo = {
                "type": tipo,
                "x": str(int(float(x))), "y": str(int(float(y))),
                "width": str(int(float(w))), "height": str(int(float(h))),
                "aligned": "0", "scaled": "1",
                "activo": True,
                "color_tipo": "#AAAAAA",
                "nombre_legible": f"{tipo}_{next_num}"
            }
            if pattern:
                nuevo["pattern"] = pattern
            if tipo == "AttributeImage":
                nuevo["attribute"] = attr_var.get()
            if tipo in ("HintText", "ItemsList", "ItemText", "GameTitle", "GameInfo"):
                nuevo["color"] = "#FFFFFF"
            if tipo == "MenuIcon":
                nuevo["scaled"] = "0"
            self.elementos[nombre] = nuevo
            self.actualizar_combo_segun_pantalla()
            self.current_element.set(nombre)
            self.actualizar_campos_elemento()
            self.actualizar_rectangulo(nombre, is_info=False)
            self.levantar_rectangulos()
            self.marcar_modificado()
            dialog.destroy()

        ttk.Button(dialog, text="Aceptar", command=aceptar).pack(pady=10)
        ttk.Button(dialog, text="Cancelar", command=dialog.destroy).pack()

    def eliminar_elemento(self):
        nombre = self.current_element.get()
        if nombre.startswith("main") and not nombre.startswith("mainINF"):
            if nombre in ["main2","main3","main4","main5","main6","main7","main8"]:
                messagebox.showwarning("Advertencia", "No se puede eliminar un elemento base.")
                return
            if nombre in self.elementos:
                del self.elementos[nombre]
                self.borrar_rectangulo(nombre)
                self.actualizar_combo_segun_pantalla()
                if self.elementos:
                    self.current_element.set(list(self.elementos.keys())[0])
                self.actualizar_campos_elemento()
                self.marcar_modificado()
        else:
            messagebox.showwarning("Advertencia", "Para eliminar elementos de Info Screen usa la pestaña Info.")

    def agregar_elemento_info(self):
        dialog = tk.Toplevel(self.master)
        dialog.title("Agregar elemento INFO")
        dialog.geometry("400x500")
        dialog.transient(self.master)
        dialog.grab_set()

        tipo_var = tk.StringVar(value="StaticImage")
        pattern_var = tk.StringVar(value="")
        ancho_var = tk.StringVar(value="100")
        alto_var = tk.StringVar(value="100")
        x_var = tk.StringVar(value="200")
        y_var = tk.StringVar(value="200")

        tipos = ["StaticImage", "ItemCover", "GameImage", "InfoCover", "InfoTitle", "InfoDetails", "InfoBackground", "HintText", "ItemsList"]
        ttk.Label(dialog, text="Tipo:").pack(pady=5)
        combo_tipo = ttk.Combobox(dialog, textvariable=tipo_var, values=tipos, state="readonly")
        combo_tipo.pack()

        pattern_frame = ttk.Frame(dialog)
        ttk.Label(pattern_frame, text="Pattern (COV, SCR, LGO, etc.):").pack(anchor=tk.W)
        pattern_entry = ttk.Entry(pattern_frame, textvariable=pattern_var, width=20)
        pattern_entry.pack(fill=tk.X)

        def actualizar_pattern(*args):
            if tipo_var.get() in ("ItemCover", "GameImage", "InfoCover"):
                pattern_frame.pack(fill=tk.X, pady=5)
            else:
                pattern_frame.pack_forget()
        tipo_var.trace('w', actualizar_pattern)
        actualizar_pattern()

        ttk.Label(dialog, text="Ancho:").pack(pady=5)
        ttk.Entry(dialog, textvariable=ancho_var).pack()
        ttk.Label(dialog, text="Alto:").pack(pady=5)
        ttk.Entry(dialog, textvariable=alto_var).pack()
        ttk.Label(dialog, text="X:").pack(pady=5)
        ttk.Entry(dialog, textvariable=x_var).pack()
        ttk.Label(dialog, text="Y:").pack(pady=5)
        ttk.Entry(dialog, textvariable=y_var).pack()

        def aceptar():
            tipo = tipo_var.get()
            pattern = pattern_var.get()
            w = ancho_var.get()
            h = alto_var.get()
            x = x_var.get()
            y = y_var.get()
            nums = [int(k[7:]) for k in self.elementos_info.keys() if k.startswith("mainINF") and k[7:].isdigit()]
            next_num = max(nums) + 1 if nums else 0
            nombre = f"mainINF{next_num}"
            nuevo = {
                "type": tipo,
                "x": str(int(float(x))), "y": str(int(float(y))),
                "width": str(int(float(w))), "height": str(int(float(h))),
                "aligned": "0", "scaled": "1",
                "activo": True,
                "color_tipo": "#AAAAAA",
                "nombre_legible": f"{tipo}_{next_num}"
            }
            if pattern:
                nuevo["pattern"] = pattern
            if tipo in ("HintText", "InfoTitle", "InfoDetails"):
                nuevo["color"] = "#FFFFFF"
            if tipo == "ItemsList":
                nuevo["color"] = "#FFFFFF"
            self.elementos_info[nombre] = nuevo
            self.actualizar_combo_segun_pantalla()
            self.current_element.set(nombre)
            self.actualizar_campos_elemento()
            self.actualizar_rectangulo(nombre, is_info=True)
            self.levantar_rectangulos()
            self.marcar_modificado()
            dialog.destroy()

        ttk.Button(dialog, text="Aceptar", command=aceptar).pack(pady=10)
        ttk.Button(dialog, text="Cancelar", command=dialog.destroy).pack()

    def eliminar_elemento_info(self):
        nombre = self.current_element.get()
        if nombre.startswith("mainINF") and nombre in self.elementos_info:
            if nombre in ["mainINF0", "mainINF1", "mainINF2", "mainINF3"]:
                messagebox.showwarning("Advertencia", "No se puede eliminar un elemento base de Info Screen.")
                return
            del self.elementos_info[nombre]
            self.borrar_rectangulo(nombre)
            self.actualizar_combo_segun_pantalla()
            if self.elementos_info:
                self.current_element.set(list(self.elementos_info.keys())[0])
            self.actualizar_campos_elemento()
            self.marcar_modificado()
        else:
            messagebox.showwarning("Advertencia", "No es un elemento de Info Screen o no existe.")

    def obtener_diccionario_actual(self):
        return self.elementos_info if self.current_screen.get() == "info" else self.elementos

    def actualizar_todos_los_rectangulos(self):
        d = self.obtener_diccionario_actual()
        for nombre, datos in d.items():
            if datos.get("activo", False):
                self.actualizar_rectangulo(nombre, is_info=(self.current_screen.get()=="info"))
        self.levantar_rectangulos()

    def actualizar_rectangulo(self, nombre, is_info=False):
        d = self.elementos_info if is_info else self.elementos
        if nombre not in d:
            return
        datos = d[nombre]
        if not datos.get("activo", False):
            self.borrar_rectangulo(nombre)
            return
        x = int(float(datos.get("x", 0)))
        y = int(float(datos.get("y", 0)))
        w = int(float(datos.get("width", 100)))
        h = int(float(datos.get("height", 100)))
        color = datos.get("color_tipo", "#FFA500")
        nombre_mostrar = datos.get("nombre_legible", datos.get("type", nombre))

        if nombre in self.rect_ids:
            rect_id, handles, text_id = self.rect_ids[nombre]
            self.canvas.coords(rect_id, x, y, x+w, y+h)
            self.canvas.coords(text_id, x + w//2, y + h//2)
            pos = [(x, y), (x+w, y), (x, y+h), (x+w, y+h)]
            for i, (px, py) in enumerate(pos):
                if i < len(handles):
                    self.canvas.coords(handles[i], px-4, py-4, px+4, py+4)
        else:
            rect_id = self.canvas.create_rectangle(x, y, x+w, y+h,
                                                   outline=color, fill=color,
                                                   stipple="gray50",
                                                   tags=(nombre, "rectangulo", "info" if is_info else "main"))
            text_id = self.canvas.create_text(x + w//2, y + h//2,
                                              text=nombre_mostrar,
                                              fill="white", font=("Arial", 8),
                                              tags=(nombre, "texto", "info" if is_info else "main"))
            handles = []
            for px, py in [(x, y), (x+w, y), (x, y+h), (x+w, y+h)]:
                h_id = self.canvas.create_rectangle(px-4, py-4, px+4, py+4,
                                                    fill="white", outline="black",
                                                    tags=(nombre, "handle", "info" if is_info else "main"))
                handles.append(h_id)
            self.rect_ids[nombre] = (rect_id, handles, text_id)
        self.levantar_rectangulos()

    def levantar_rectangulos(self):
        for _, (rect_id, handles, text_id) in self.rect_ids.items():
            self.canvas.lift(rect_id)
            for h in handles:
                self.canvas.lift(h)
            self.canvas.lift(text_id)

    def borrar_rectangulo(self, nombre):
        if nombre in self.rect_ids:
            rect_id, handles, text_id = self.rect_ids[nombre]
            self.canvas.delete(rect_id)
            for h in handles:
                self.canvas.delete(h)
            self.canvas.delete(text_id)
            del self.rect_ids[nombre]

    def borrar_todos_rectangulos(self):
        for nombre in list(self.rect_ids.keys()):
            self.borrar_rectangulo(nombre)

    def actualizar_campos_elemento(self):
        nombre = self.current_element.get()
        d = self.obtener_diccionario_actual()
        if nombre not in d:
            return
        datos = d[nombre]
        self.activo_var.set(datos.get("activo", True))
        for widget in self.atributos_frame.winfo_children():
            widget.destroy()
        self.campos_widgets.clear()
        atributos = ["x", "y", "width", "height", "aligned", "scaled", "pattern", "color", "default"]
        for attr in atributos:
            if attr in datos:
                row = ttk.Frame(self.atributos_frame)
                row.pack(fill=tk.X, pady=2)
                ttk.Label(row, text=f"{attr}:", width=12).pack(side=tk.LEFT)
                var = tk.StringVar(value=datos[attr])
                entry = ttk.Entry(row, textvariable=var, width=15)
                entry.pack(side=tk.LEFT, padx=5)
                entry.bind("<KeyRelease>", lambda e, n=nombre, a=attr, v=var: self.actualizar_desde_campo(n, a, v))
                self.campos_widgets[attr] = var
        ttk.Button(self.atributos_frame, text="Guardar cambios", command=self.guardar_campos_elemento).pack(pady=5)

    def actualizar_desde_campo(self, nombre, attr, var):
        d = self.obtener_diccionario_actual()
        if attr in ("x", "y", "width", "height"):
            try:
                val = int(float(var.get()))
                d[nombre][attr] = str(val)
                var.set(str(val))
            except:
                d[nombre][attr] = var.get()
        else:
            d[nombre][attr] = var.get()
        self.actualizar_rectangulo(nombre, is_info=(self.current_screen.get()=="info"))
        self.marcar_modificado()

    def guardar_campos_elemento(self):
        nombre = self.current_element.get()
        d = self.obtener_diccionario_actual()
        for attr, var in self.campos_widgets.items():
            if attr in ("x", "y", "width", "height"):
                try:
                    val = int(float(var.get()))
                    d[nombre][attr] = str(val)
                except:
                    d[nombre][attr] = var.get()
            else:
                d[nombre][attr] = var.get()
        self.actualizar_rectangulo(nombre, is_info=(self.current_screen.get()=="info"))
        self.marcar_modificado()
        messagebox.showinfo("Info", f"Elemento {nombre} actualizado")

    def resaltar_rectangulo_seleccionado(self):
        for nombre, (rect_id, _, _) in self.rect_ids.items():
            d = self.obtener_diccionario_actual()
            default_color = d.get(nombre, {}).get("color_tipo", "#FFA500") if nombre in d else "#FFA500"
            self.canvas.itemconfig(rect_id, outline=default_color)
        nombre_sel = self.current_element.get()
        if nombre_sel in self.rect_ids:
            rect_id, _, _ = self.rect_ids[nombre_sel]
            self.canvas.itemconfig(rect_id, outline="red")

    def cargar_background(self):
        archivo = filedialog.askopenfilename(title="Imagen de fondo", filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if archivo:
            self.background_path = archivo
            self.bg_image = Image.open(archivo)
            self.actualizar_canvas()
            self.levantar_rectangulos()
            self.marcar_modificado()

    def cargar_design(self):
        archivo = filedialog.askopenfilename(title="Diseño superpuesto", filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if archivo:
            self.design_path = archivo
            self.design_image = Image.open(archivo)
            self.actualizar_canvas()
            self.levantar_rectangulos()
            self.marcar_modificado()

    def actualizar_canvas(self):
        if not self.bg_image:
            self.canvas.config(scrollregion=(0, 0, 1024, 768))
            return
        self.canvas.config(scrollregion=(0, 0, self.bg_image.width, self.bg_image.height))
        self.bg_tk = ImageTk.PhotoImage(self.bg_image)
        if self.canvas_image_id:
            self.canvas.delete(self.canvas_image_id)
        self.canvas_image_id = self.canvas.create_image(0, 0, anchor=tk.NW, image=self.bg_tk)
        if self.design_image:
            self.design_tk = ImageTk.PhotoImage(self.design_image)
            if self.canvas_design_id:
                self.canvas.delete(self.canvas_design_id)
            self.canvas_design_id = self.canvas.create_image(0, 0, anchor=tk.NW, image=self.design_tk)

    def on_canvas_motion(self, event):
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        item = self.canvas.find_closest(x, y)[0]
        tags = self.canvas.gettags(item)
        if "handle" in tags:
            self.canvas.config(cursor="size_nw_se")
        else:
            self.canvas.config(cursor="")

    def on_canvas_click(self, event):
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        overlapping = self.canvas.find_overlapping(x-2, y-2, x+2, y+2)
        rect_item = None
        for item in overlapping:
            if "rectangulo" in self.canvas.gettags(item):
                rect_item = item
                break
        if rect_item is None:
            rect_item = self.canvas.find_closest(x, y)[0]
        tags = self.canvas.gettags(rect_item)
        nombre = None
        for t in tags:
            if t.startswith("main"):
                nombre = t
                break
        if nombre:
            if "info" in tags:
                self.current_screen.set("info")
                self.screen_combo.set("info")
                self.info_label.config(text="Editando pantalla INFO")
                self.actualizar_combo_segun_pantalla()
            else:
                self.current_screen.set("main")
                self.screen_combo.set("main")
                self.info_label.config(text="Editando pantalla PRINCIPAL")
                self.actualizar_combo_segun_pantalla()
            self.current_element.set(nombre)
            self.actualizar_campos_elemento()
            self.resaltar_rectangulo_seleccionado()
            if "handle" in tags:
                self.drag_data["resize_handle"] = True
                coords = self.canvas.coords(rect_item)
                self.drag_data["handle_x"] = (coords[0] + coords[2]) / 2
                self.drag_data["handle_y"] = (coords[1] + coords[3]) / 2
            else:
                self.drag_data["resize_handle"] = False
            self.drag_data["item"] = nombre
            self.drag_data["x"] = x
            self.drag_data["y"] = y
            d = self.obtener_diccionario_actual()
            datos = d[nombre]
            self.drag_data["orig_x"] = int(float(datos.get("x", 0)))
            self.drag_data["orig_y"] = int(float(datos.get("y", 0)))
            self.drag_data["orig_w"] = int(float(datos.get("width", 100)))
            self.drag_data["orig_h"] = int(float(datos.get("height", 100)))

    def on_canvas_drag(self, event):
        if not self.drag_data.get("item"):
            return
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        dx = x - self.drag_data["x"]
        dy = y - self.drag_data["y"]
        nombre = self.drag_data["item"]
        d = self.obtener_diccionario_actual()
        if nombre not in d:
            return
        if self.drag_data.get("resize_handle"):
            new_w = max(20, self.drag_data["orig_w"] + dx)
            new_h = max(20, self.drag_data["orig_h"] + dy)
            d[nombre]["width"] = str(int(new_w))
            d[nombre]["height"] = str(int(new_h))
            self.actualizar_rectangulo(nombre, is_info=(self.current_screen.get()=="info"))
            self.actualizar_campos_elemento()
            self.drag_data["orig_w"] = new_w
            self.drag_data["orig_h"] = new_h
            self.drag_data["x"] = x
            self.drag_data["y"] = y
        else:
            new_x = self.drag_data["orig_x"] + dx
            new_y = self.drag_data["orig_y"] + dy
            d[nombre]["x"] = str(int(new_x))
            d[nombre]["y"] = str(int(new_y))
            self.actualizar_rectangulo(nombre, is_info=(self.current_screen.get()=="info"))
            self.actualizar_campos_elemento()
            self.drag_data["orig_x"] = new_x
            self.drag_data["orig_y"] = new_y
            self.drag_data["x"] = x
            self.drag_data["y"] = y
        self.marcar_modificado()

    def on_canvas_release(self, event):
        self.drag_data = {}

    def guardar_proyecto(self):
        archivo = filedialog.asksaveasfilename(defaultextension=".opltheme", filetypes=[("Proyecto OPL Theme", "*.opltheme")])
        if archivo:
            datos = {
                "meta": {"version": 2, "fecha_guardado": datetime.now().isoformat()},
                "tema": {
                    "nombre": self.nombre_tema.get(),
                    "autor": self.autor.get(),
                    "fecha": self.fecha.get(),
                    "bg_color": self.bg_color.get(),
                    "text_color": self.text_color.get(),
                    "sel_text_color": self.sel_text_color.get(),
                    "font1": self.font1.get(),
                    "font2": self.font2.get(),
                    "font3": self.font3.get(),
                    "default_font": self.default_font.get()
                },
                "imagenes": {
                    "background_path": self.background_path,
                    "design_path": self.design_path
                },
                "elementos_fijos": self.elementos_fijos,
                "elementos": self.elementos,
                "elementos_info": self.elementos_info,
                "current_element": self.current_element.get(),
                "current_screen": self.current_screen.get()
            }
            with open(archivo, "w", encoding="utf-8") as f:
                json.dump(datos, f, indent=4, ensure_ascii=False)
            self.modified = False
            messagebox.showinfo("Éxito", "Proyecto guardado.")

    def cargar_proyecto(self):
        archivo = filedialog.askopenfilename(filetypes=[("Proyecto OPL Theme", "*.opltheme")])
        if archivo:
            with open(archivo, "r", encoding="utf-8") as f:
                datos = json.load(f)
            tema = datos.get("tema", {})
            self.nombre_tema.set(tema.get("nombre", "oscar26"))
            self.autor.set(tema.get("autor", "Lauchon"))
            self.fecha.set(tema.get("fecha", datetime.now().strftime('%d-%m-%y')))
            self.bg_color.set(tema.get("bg_color", "#000000"))
            self.text_color.set(tema.get("text_color", "#FFFFFF"))
            self.sel_text_color.set(tema.get("sel_text_color", "#FFAA00"))
            self.font1.set(tema.get("font1", "1.ttf"))
            self.font2.set(tema.get("font2", "2.ttf"))
            self.font3.set(tema.get("font3", "3.ttf"))
            self.default_font.set(tema.get("default_font", "3.ttf"))
            bg_path = datos.get("imagenes", {}).get("background_path")
            design_path = datos.get("imagenes", {}).get("design_path")
            if bg_path and os.path.exists(bg_path):
                self.cargar_background_archivo(bg_path)
            else:
                self.background_path = None
                self.bg_image = None
                self.actualizar_canvas()
            if design_path and os.path.exists(design_path):
                self.cargar_design_archivo(design_path)
            else:
                self.design_path = None
                self.design_image = None
                self.actualizar_canvas()
            self.elementos_fijos = datos.get("elementos_fijos", self.elementos_fijos)
            self.elementos = datos.get("elementos", self.elementos)
            self.elementos_info = datos.get("elementos_info", self.elementos_info)
            self.current_screen.set(datos.get("current_screen", "main"))
            self.actualizar_combo_segun_pantalla()
            cur = datos.get("current_element", "main3")
            if self.current_screen.get() == "main" and cur in self.elementos:
                self.current_element.set(cur)
            elif self.current_screen.get() == "info" and cur in self.elementos_info:
                self.current_element.set(cur)
            else:
                list_keys = list(self.elementos.keys()) if self.current_screen.get() == "main" else list(self.elementos_info.keys())
                if list_keys:
                    self.current_element.set(list_keys[0])
            self.borrar_todos_rectangulos()
            self.actualizar_todos_los_rectangulos()
            self.actualizar_campos_elemento()
            self.resaltar_rectangulo_seleccionado()
            self.modified = False
            messagebox.showinfo("Éxito", "Proyecto cargado.")

    def cargar_background_archivo(self, archivo):
        self.background_path = archivo
        self.bg_image = Image.open(archivo)
        self.actualizar_canvas()
        self.levantar_rectangulos()
        self.marcar_modificado()

    def cargar_design_archivo(self, archivo):
        self.design_path = archivo
        self.design_image = Image.open(archivo)
        self.actualizar_canvas()
        self.levantar_rectangulos()
        self.marcar_modificado()

    def exportar_tema(self):
        carpeta = filedialog.askdirectory(title="Selecciona la carpeta donde crear el tema")
        if not carpeta:
            return
        nombre_carpeta = f"thm_{self.nombre_tema.get().replace(' ', '_')}"
        ruta_tema = os.path.join(carpeta, nombre_carpeta)
        try:
            os.makedirs(ruta_tema, exist_ok=True)
            cfg_path = os.path.join(ruta_tema, "conf_theme.cfg")
            self.generar_cfg_a_ruta(cfg_path)
            if self.background_path and os.path.exists(self.background_path):
                shutil.copy(self.background_path, os.path.join(ruta_tema, "background.png"))
            if self.design_path and os.path.exists(self.design_path):
                shutil.copy(self.design_path, os.path.join(ruta_tema, "design.png"))
            for font_var in [self.default_font, self.font1, self.font2, self.font3]:
                nom_font = font_var.get()
                if nom_font and os.path.exists(nom_font):
                    shutil.copy(nom_font, os.path.join(ruta_tema, nom_font))
            messagebox.showinfo("Éxito", f"Tema exportado en:\n{ruta_tema}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def generar_cfg_a_ruta(self, ruta):
        lineas = []
        lineas.append(f"# Nombre Del Tema: {self.nombre_tema.get()}")
        lineas.append(f"# Nombre Del Creador: {self.autor.get()}")
        lineas.append(f"# Fecha De Realizacion: {self.fecha.get()}")
        lineas.append("")
        lineas.append(f"bg_color={self.bg_color.get()}")
        lineas.append(f"text_color={self.text_color.get()}")
        lineas.append(f"sel_text_color={self.sel_text_color.get()}")
        if self.default_font.get():
            lineas.append(f"default_font={self.default_font.get()}")
        if self.font1.get():
            lineas.append(f"font1={self.font1.get()}")
        if self.font2.get():
            lineas.append(f"font2={self.font2.get()}")
        if self.font3.get():
            lineas.append(f"font3={self.font3.get()}")
        lineas.append("")
        for nombre in ["main0", "main1"]:
            datos = self.elementos_fijos[nombre]
            lineas.append(f"{nombre}:")
            for attr in ["type", "pattern", "default", "aligned", "scaled", "width", "height"]:
                if attr in datos and datos[attr]:
                    lineas.append(f"\t{attr}={datos[attr]}")
            lineas.append("")
        activos = [self.elementos[k] for k in sorted(self.elementos.keys(), key=lambda x: int(x[4:])) if self.elementos[k].get("activo", False)]
        for idx, datos in enumerate(activos, start=2):
            lineas.append(f"main{idx}:")
            lineas.append(f"\ttype={datos['type']}")
            for attr in ["pattern", "default", "x", "y", "aligned", "scaled", "width", "height", "color"]:
                if attr in datos and datos[attr]:
                    lineas.append(f"\t{attr}={datos[attr]}")
            lineas.append("")
        lineas.append("# ========== INFO SCREEN ==========")
        for clave in sorted(self.elementos_info.keys(), key=lambda x: int(x[7:]) if x[7:].isdigit() else 0):
            datos = self.elementos_info[clave]
            if not datos.get("activo", False):
                continue
            lineas.append(f"{clave}:")
            lineas.append(f"\ttype={datos['type']}")
            for attr in ["pattern", "default", "x", "y", "aligned", "scaled", "width", "height", "color"]:
                if attr in datos and datos[attr]:
                    lineas.append(f"\t{attr}={datos[attr]}")
            lineas.append("")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas))

    def generar_cfg(self):
        archivo = filedialog.asksaveasfilename(defaultextension=".cfg", filetypes=[("Archivos CFG", "*.cfg")], initialfile="conf_theme.cfg")
        if archivo:
            self.generar_cfg_a_ruta(archivo)
            messagebox.showinfo("Éxito", f"Archivo guardado en:\n{archivo}")

# ====================== HERRAMIENTA 4: PENDRIVE ======================
class PendriveTool(ctk.CTkFrame):
    def __init__(self, parent, output_dir):
        super().__init__(parent)
        self.output_dir = output_dir
        self.archivos = []
        self.unidades = []
        self.espacio_libre = 0
        self.pendrive_seleccionado = None
        self.create_widgets()
        self.detectar_unidades()

    def create_widgets(self):
        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        frame_pendrive = ctk.CTkFrame(main)
        frame_pendrive.pack(fill="x", pady=5)
        ctk.CTkLabel(frame_pendrive, text="💾 Seleccionar unidad:").pack(side="left", padx=5)
        self.combo_unidades = ctk.CTkComboBox(frame_pendrive, width=300, command=self.seleccionar_unidad)
        self.combo_unidades.pack(side="left", padx=5)
        btn_actualizar = ctk.CTkButton(frame_pendrive, text="🔄 Actualizar", command=self.detectar_unidades)
        btn_actualizar.pack(side="left", padx=5)
        ToolTip(btn_actualizar, "Vuelve a detectar las unidades de almacenamiento.")
        self.info_pendrive = ctk.CTkLabel(frame_pendrive, text="")
        self.info_pendrive.pack(side="left", padx=10)

        frame_archivos = ctk.CTkFrame(main)
        frame_archivos.pack(fill="both", expand=True, pady=10)
        ctk.CTkLabel(frame_archivos, text="📋 Archivos ISO seleccionados", font=("Arial", 12, "bold")).pack(anchor="w")
        self.lista = tk.Listbox(frame_archivos, bg="#3c3c3c", fg="white", selectbackground="#4a90e2")
        self.lista.pack(fill="both", expand=True, pady=5)

        botones = ctk.CTkFrame(frame_archivos)
        botones.pack(fill="x")
        btn_add = ctk.CTkButton(botones, text="➕ Agregar ISOs", command=self.seleccionar_archivos)
        btn_add.pack(side="left", padx=5)
        ToolTip(btn_add, "Selecciona uno o varios archivos ISO.")
        btn_remove = ctk.CTkButton(botones, text="❌ Eliminar seleccionado", command=self.eliminar_seleccionado, fg_color="#f44336")
        btn_remove.pack(side="left", padx=5)
        ToolTip(btn_remove, "Elimina el ISO seleccionado de la lista.")
        btn_clear = ctk.CTkButton(botones, text="🗑️ Limpiar todo", command=self.limpiar_lista, fg_color="#f44336")
        btn_clear.pack(side="left", padx=5)
        ToolTip(btn_clear, "Elimina todos los ISOs de la lista.")
        # Botón Tutorial
        ctk.CTkButton(botones, text="📘 Tutorial", command=self.mostrar_tutorial, width=100).pack(side="left", padx=5)

        estado_frame = ctk.CTkFrame(main)
        estado_frame.pack(fill="x", pady=5)
        self.label_total = ctk.CTkLabel(estado_frame, text="Total: 0 GB", font=("Arial", 14, "bold"))
        self.label_total.pack(side="left", padx=10)
        self.label_estado = ctk.CTkLabel(estado_frame, text="", font=("Arial", 12, "bold"))
        self.label_estado.pack(side="left", padx=10)

        self.figura, self.ax = plt.subplots(figsize=(4, 3), dpi=80)
        self.figura.patch.set_facecolor("#2b2b2b")
        self.ax.set_facecolor("#2b2b2b")
        self.canvas = FigureCanvasTkAgg(self.figura, master=main)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, pady=10)

    def detectar_unidades(self):
        self.unidades = []
        if os.name == 'nt':
            import string
            from ctypes import windll
            drives = []
            bitmask = windll.kernel32.GetLogicalDrives()
            for letter in string.ascii_uppercase:
                if bitmask & 1:
                    drives.append(f"{letter}:\\")
                bitmask >>= 1
            for drive in drives:
                try:
                    uso = shutil.disk_usage(drive)
                    total_gb = uso.total / (1024**3)
                    libre_gb = uso.free / (1024**3)
                    drive_type = windll.kernel32.GetDriveTypeW(drive)
                    tipo = "PENDRIVE" if drive_type == 2 else "DISCO"
                    self.unidades.append({
                        "letra": drive,
                        "total": uso.total,
                        "libre": uso.free,
                        "tipo": tipo,
                        "total_gb": total_gb,
                        "libre_gb": libre_gb
                    })
                except:
                    pass
        self.actualizar_combo_unidades()

    def actualizar_combo_unidades(self):
        valores = [f"{u['letra']} - {u['tipo']} - {u['libre_gb']:.1f} GB libres" for u in self.unidades]
        self.combo_unidades.configure(values=valores)
        if valores:
            self.combo_unidades.set(valores[0])
            self.seleccionar_unidad()

    def seleccionar_unidad(self, event=None):
        seleccion = self.combo_unidades.get()
        if seleccion:
            letra = seleccion.split(" - ")[0]
            for u in self.unidades:
                if u['letra'] == letra:
                    self.pendrive_seleccionado = u
                    self.espacio_libre = u['libre']
                    self.info_pendrive.configure(text=f"📌 {u['letra']} - {u['tipo']} - {u['libre_gb']:.1f} GB libres / {u['total_gb']:.1f} GB totales")
                    self.actualizar_estado_pendrive()
                    break

    def seleccionar_archivos(self):
        archivos = filedialog.askopenfilenames(filetypes=[("ISO", "*.iso")])
        for a in archivos:
            if not any(a == r for r, _, _ in self.archivos):
                nombre = os.path.basename(a)
                tamaño = os.path.getsize(a)
                self.archivos.append((a, nombre, tamaño))
        self.actualizar_interfaz()

    def eliminar_seleccionado(self):
        sel = self.lista.curselection()
        if sel:
            idx = sel[0]
            del self.archivos[idx]
            self.actualizar_interfaz()

    def limpiar_lista(self):
        if messagebox.askyesno("Confirmar", "¿Eliminar todos los ISOs?"):
            self.archivos = []
            self.actualizar_interfaz()

    def actualizar_interfaz(self):
        self.lista.delete(0, tk.END)
        total_bytes = 0
        for _, nombre, tamaño in self.archivos:
            total_bytes += tamaño
            gb = tamaño / (1024**3)
            self.lista.insert(tk.END, f"{nombre} - {gb:.2f} GB")
        total_gb = total_bytes / (1024**3)
        self.label_total.configure(text=f"Total: {total_gb:.2f} GB")
        self.actualizar_grafico()
        self.actualizar_estado_pendrive()

    def actualizar_grafico(self):
        self.ax.clear()
        if not self.archivos:
            self.ax.text(0.5, 0.5, "Sin datos", ha='center', va='center', color='white', fontsize=12)
        else:
            nombres = [nombre[:12] + "..." for _, nombre, _ in self.archivos]
            tamaños = [t for _, _, t in self.archivos]
            colores = plt.cm.Set3(range(len(self.archivos)))
            self.ax.pie(tamaños, labels=nombres, autopct='%1.1f%%', colors=colores, textprops={'color': 'white', 'fontsize': 8})
        self.ax.set_facecolor("#2b2b2b")
        self.figura.patch.set_facecolor("#2b2b2b")
        self.canvas.draw()

    def actualizar_estado_pendrive(self):
        if not self.pendrive_seleccionado:
            self.label_estado.configure(text="Selecciona un pendrive", text_color="orange")
            return
        total_bytes = sum(t for _, _, t in self.archivos)
        total_gb = total_bytes / (1024**3)
        libre_gb = self.pendrive_seleccionado["libre_gb"]
        if total_bytes <= self.pendrive_seleccionado["libre"]:
            sobra = libre_gb - total_gb
            self.label_estado.configure(text=f"✅ ENTRAN - Sobran {sobra:.1f} GB", text_color="green")
        else:
            falta = total_gb - libre_gb
            self.label_estado.configure(text=f"❌ NO ENTRAN - Faltan {falta:.1f} GB", text_color="red")

    def mostrar_tutorial(self):
        if hasattr(self.master, "crear_tutoriales"):
            self.master.crear_tutoriales()
        tut_path = os.path.join(os.getcwd(), "tutoriales", "Pendrive.txt")
        if os.path.exists(tut_path):
            os.startfile(tut_path)
        else:
            messagebox.showinfo("Tutorial", "No se encontró el tutorial. Asegúrate de tener la carpeta 'tutoriales'.")

# ====================== CLASE PRINCIPAL ======================
class PS2Multitool(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Lauchón OPL Studio - Creador de artes y temas para PS2")
        self.geometry("1300x800")
        self.minsize(1100, 700)

        self.output_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(self.output_dir, exist_ok=True)

        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_box3d = self.tabview.add("📦 Box 3D")
        self.tab_arts = self.tabview.add("🎨 Arts")
        self.tab_theme = self.tabview.add("🎨 Theme Editor")
        self.tab_pendrive = self.tabview.add("💾 Pendrive")

        self.box3d = Box3DTool(self.tab_box3d, self.output_dir)
        self.box3d.pack(fill="both", expand=True)

        self.arts = ArtsTool(self.tab_arts, self.output_dir)
        self.arts.pack(fill="both", expand=True)

        self.theme = ThemeTool(self.tab_theme, self.output_dir)
        self.theme.pack(fill="both", expand=True)

        self.pendrive = PendriveTool(self.tab_pendrive, self.output_dir)
        self.pendrive.pack(fill="both", expand=True)

        self.crear_tutoriales()   # Genera la carpeta y los archivos .txt

        self.help_label = ctk.CTkLabel(self, text="Selecciona una herramienta para ver su descripción.", font=("Arial", 10), wraplength=1000)
        self.help_label.pack(side="bottom", fill="x", padx=10, pady=5)
        self.tabview.configure(command=self.on_tab_change)

    def on_tab_change(self, event=None):
        tab = self.tabview.get()
        textos = {
            "📦 Box 3D": "Convierte carátulas 140x200 en cajas 3D de PlayStation 2. Puedes procesar una o varias imágenes a la vez.",
            "🎨 Arts": "Genera carátulas, discos, fondos, screens y logos para OPL combinando tus imágenes con plantillas.",
            "🎨 Theme Editor": "Editor visual de temas OPL: arrastra elementos, ajusta coordenadas, fuentes y colores.",
            "💾 Pendrive": "Suma el tamaño de tus ISOs y comprueba si entran en el pendrive seleccionado. Incluye gráfico de torta."
        }
        self.help_label.configure(text=textos.get(tab, ""))

    def crear_tutoriales(self):
        """Crea la carpeta 'tutoriales' y los archivos .txt con explicaciones."""
        import os
        tut_dir = os.path.join(os.getcwd(), "tutoriales")
        os.makedirs(tut_dir, exist_ok=True)

        tutorials = {
            "Box3D.txt": """📦 BOX 3D - Creador de cajas 3D

¿Para qué sirve?
Convierte una carátula común (140x200) en una caja tridimensional de PlayStation 2.
Ideal para temas de OPL que muestran las cajas con relieve.

Cómo usarlo:
1. Haz clic en "Cargar imagen" y selecciona tu carátula.
2. Opcional: cambia la carpeta de destino.
3. Haz clic en "Generar" (botón individual) o "Procesar lote".
4. Guarda la caja generada (PNG).

💡 El archivo 'caja ps2_2.png' debe estar junto al programa.
""",
            "Arts.txt": """🎨 GENERADOR DE ART PERSONALIZADO

¿Para qué sirve?
Crea carátulas, discos, fondos, screens y logos para OPL usando tus propias imágenes.
Las plantillas tienen transparencia para que se vea tu imagen.

Cómo usarlo:
1. Marca los elementos que quieras generar (carátula, disco, etc.).
2. Presiona "Seleccionar" debajo de cada tipo y elige tu imagen.
3. Verás una vista previa de cómo quedará combinada con la plantilla.
4. Puedes generar uno por uno (botón "Generar") o todos los marcados a la vez.
5. Elige la carpeta de destino.
6. ¡Listo! Tus artes estarán en formato PNG listas para la PS2.

📁 Las plantillas están en la carpeta 'templates'. Puedes personalizarlas siempre que mantengas la transparencia donde debe verse la imagen.
""",
            "Pendrive.txt": """💾 CALCULADOR DE TAMAÑO PARA PENDRIVE

¿Para qué sirve?
Te ayuda a saber si una lista de juegos (archivos ISO) entra en tu pendrive.

Cómo usarlo:
1. Selecciona la unidad de tu pendrive (el programa la detecta automáticamente).
2. Agrega archivos ISO con el botón "➕ Agregar ISOs" o pegando rutas (Ctrl+V).
3. Verás el tamaño total y un gráfico de torta.
4. El programa te dirá si ENTRAN (verde) o NO ENTRAN (rojo), y cuánto espacio sobra o falta.
5. Puedes eliminar elementos seleccionados o limpiar toda la lista.

✅ Ideal para quienes cargan juegos recurrentemente y quieren planificar.
""",
            "ThemeEditor.txt": """🎨 EDITOR DE TEMAS OPL (Herramienta estrella)

¿Para qué sirve?
Editor visual completo para crear y modificar temas de OPL. Permite mover, redimensionar, cambiar colores, fuentes y exportar el tema listo para la PS2.

📋 INTERFAZ DEL EDITOR:

🔹 Barra superior:
   - Cargar fondo (Background)
   - Cargar diseño (Design) – máscara decorativa opcional
   - Guardar proyecto / Cargar proyecto
   - Exportar tema
   - Generar CFG

🔹 PANEL IZQUIERDO (3 pestañas):

   • GENERAL:
        - Nombre del tema, autor, fecha.
        - Colores globales (bg_color, text_color, sel_text_color).
        - Fuentes (archivos .ttf).

   • ELEMENTOS (pantalla principal):
        - Lista desplegable: elige el elemento a editar (ItemsList, Cover, HintText, etc.).
        - Activo / Inactivo.
        - Atributos: X, Y, width, height, pattern, color, etc.
        - Botones: Centrar, Duplicar, Agregar elemento, Eliminar.

   • INFO SCREEN (pantalla de información del juego):
        - Mismos controles pero para los elementos de InfoScreen (InfoCover, InfoDetails, etc.).

🔹 LIENZO DERECHO:
   - Muestra el fondo y los rectángulos de cada elemento.
   - Puedes ARRASTRAR un rectángulo para moverlo.
   - Puedes REDIMENSIONARLO usando los cuadraditos blancos de las esquinas.
   - El nombre del elemento aparece dentro del rectángulo (ej. "Cover (COV)", "ItemsList").

📌 CÓMO USARLO PASO A PASO:

1. Carga una imagen de fondo (Background).
2. (Opcional) Carga un diseño decorativo (Design).
3. En la pestaña General, ajusta el nombre, colores y fuentes.
4. En la pestaña Elementos, selecciona cada elemento y ajústalo a tu gusto:
   - Mueve y redimensiona en el lienzo o cambia valores manualmente.
   - Usa "Agregar elemento" para añadir nuevos (tipo StaticImage, ItemCover, etc.).
5. Si quieres personalizar la pantalla de información del juego, ve a la pestaña Info Screen y repite el proceso.
6. GUARDA el proyecto (archivo .opltheme) si quieres seguir editando después.
7. EXPORTA TEMA: genera una carpeta con el nombre thm_tu_tema que contiene el archivo conf_theme.cfg y las imágenes copiadas. Copia esa carpeta a +OPL/ART/themes/ en tu dispositivo PS2.
8. También puedes generar solo el archivo conf_theme.cfg (botón "Generar CFG").

🎯 CONSEJOS:
- Si un elemento no se ve porque quedó fuera del lienzo, usa el botón "Centrar".
- Los rectángulos de colores ayudan a identificar tipos: azul=cover, verde=screenshot, etc.
- El HintText ahora está en Y=420 (visible dentro del área 640x480).

¡Disfruta creando tus propios temas profesionales para OPL! 🎮
"""
        }

        for filename, content in tutorials.items():
            path = os.path.join(tut_dir, filename)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        # No mostrar mensaje para no molestar al usuario

if __name__ == "__main__":
    try:
        app = PS2Multitool()
        app.mainloop()
    except Exception as e:
        import traceback
        traceback.print_exc()
        input("Presiona Enter para salir...")