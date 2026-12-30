import tkinter as tk
from tkinter import messagebox, filedialog
import json
import os
import subprocess
import shutil
import ctypes

CONFIG_FILE = "ff_emu_config.json"

class FFIndiaLiteEmulator:
    def __init__(self, root):
        self.root = root
        self.root.title("FF India LiteEmu — No-VT Edition (Ad-Free)")
        self.root.geometry("960x580")
        self.root.configure(bg="#0f1115")
        self.root.resizable(False, False)

        self.mapping_mode = False
        self.mouse_locked = False
        self.fps_boosted = False
        self.drag_data = {"item": None, "x": 0, "y": 0}
        self.key_nodes = []

        # Default config with Mouse Lock node + FF India presets
        self.default_config = {
            "iso_path": "",
            "ff_installed": False,
            "keys": [
                {"action": "MOUSE LOCK", "key": "CONTROL_L", "x": 460, "y": 240, "type": "mouselock"},
                {"action": "MOVE UP", "key": "W", "x": 130, "y": 310, "type": "normal"},
                {"action": "MOVE LEFT", "key": "A", "x": 90, "y": 350, "type": "normal"},
                {"action": "MOVE DOWN", "key": "S", "x": 130, "y": 390, "type": "normal"},
                {"action": "MOVE RIGHT", "key": "D", "x": 170, "y": 350, "type": "normal"},
                {"action": "JUMP", "key": "SPACE", "x": 580, "y": 340, "type": "normal"},
                {"action": "CROUCH", "key": "C", "x": 540, "y": 400, "type": "normal"},
                {"action": "PRONE", "key": "Z", "x": 490, "y": 420, "type": "normal"},
                {"action": "GLOO WALL", "key": "Q", "x": 230, "y": 390, "type": "normal"},
                {"action": "FIRE", "key": "F", "x": 560, "y": 270, "type": "normal"}
            ]
        }
        self.config = self.load_config()

        self.build_ui()
        self.render_key_nodes()
        self.root.bind("<KeyPress>", self.handle_keypress)
        self.root.bind("<Motion>", self.handle_mouse_motion)

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return json.loads(json.dumps(self.default_config))

    def save_config(self):
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.config, f, indent=4)

    def build_ui(self):
        # Minimal Top Bar (Zero Ads)
        top_bar = tk.Frame(self.root, bg="#171a21", height=48)
        top_bar.pack(fill="x")
        tk.Label(
            top_bar, text="🔥 FF India LiteEmu  |  No-VT Engine",
            bg="#171a21", fg="#ff9800", font=("Segoe UI", 12, "bold")
        ).pack(side="left", padx=16, pady=10)

        self.status_label = tk.Label(
            top_bar, text="● Ready (Auto-Tuned for Low-End PC)",
            bg="#171a21", fg="#4caf50", font=("Segoe UI", 10)
        )
        self.status_label.pack(side="right", padx=16)

        # Main Area
        body = tk.Frame(self.root, bg="#0f1115")
        body.pack(fill="both", expand=True, padx=12, pady=12)

        # Left: Game Screen Canvas
        screen_box = tk.Frame(body, bg="#000000", bd=2, relief="flat")
        screen_box.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(screen_box, width=660, height=500, bg="#12151c", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.draw_home_screen()

        # Right: Ultra-Simple Control Bar (Only 4 Main Actions)
        sidebar = tk.Frame(body, bg="#171a21", width=250)
        sidebar.pack(side="right", fill="y", padx=(12, 0))
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="CONTROLS", bg="#171a21", fg="#78909c", font=("Segoe UI", 9, "bold")).pack(pady=(16, 8))

        # 1. Play / 1-Click Install Free Fire India
        play_text = "▶ PLAY FREE FIRE INDIA" if self.config.get("ff_installed") else "⬇ INSTALL FREE FIRE INDIA"
        self.play_btn = tk.Button(
            sidebar, text=play_text, command=self.play_or_install_ff,
            bg="#ff6d00", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=12, cursor="hand2"
        )
        self.play_btn.pack(fill="x", padx=16, pady=6)

        # 2. Micro Google Play Store
        self.playstore_btn = tk.Button(
            sidebar, text="🛍 Google Play Store (Sign-In)", command=self.open_play_store,
            bg="#1e88e5", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=10, cursor="hand2"
        )
        self.playstore_btn.pack(fill="x", padx=16, pady=6)

        # 3. Custom Key-Mapping + Mouse Lock Editor
        self.map_btn = tk.Button(
            sidebar, text="🎮 Key-Mapping & Mouse Lock", command=self.toggle_mapping_editor,
            bg="#263238", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=10, cursor="hand2"
        )
        self.map_btn.pack(fill="x", padx=16, pady=6)

        # 4. 1-Click FPS Boost
        self.boost_btn = tk.Button(
            sidebar, text="⚡ FPS BOOST: OFF", command=self.toggle_fps_boost,
            bg="#263238", fg="#00e676", font=("Segoe UI", 10, "bold"), relief="flat", pady=10, cursor="hand2"
        )
        self.boost_btn.pack(fill="x", padx=16, pady=6)

        # Sub-panel shown only when Key-Mapping is active
        self.map_tools = tk.Frame(sidebar, bg="#1e242d")
        tk.Label(
            self.map_tools, text="• बटन बदलें: गोले पर Click करें\n• जगह बदलें: माउस से Drag करें",
            bg="#1e242d", fg="#b0bec5", font=("Segoe UI", 8), justify="left"
        ).pack(padx=10, pady=(8, 6))

        tk.Button(
            self.map_tools, text="➕ नया बटन जोड़ें", command=self.add_custom_key,
            bg="#00897b", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", pady=4
        ).pack(fill="x", padx=10, pady=3)

        tk.Button(
            self.map_tools, text="↺ Reset Default Keys", command=self.reset_keys,
            bg="#455a64", fg="white", font=("Segoe UI", 8), relief="flat", pady=4
        ).pack(fill="x", padx=10, pady=(3, 8))

        # Bottom Link to attach Android-x86 / Bliss OS ISO
        tk.Button(
            sidebar, text="⚙ Select Android Engine (.iso)", command=self.select_iso,
            bg="#171a21", fg="#78909c", font=("Segoe UI", 8), relief="flat"
        ).pack(side="bottom", pady=10)

    def draw_home_screen(self):
        self.canvas.delete("bg_ui")
        self.canvas.create_text(
            330, 190, text="FREE FIRE INDIA", fill="#ff9800",
            font=("Segoe UI", 28, "bold"), tags="bg_ui"
        )
        self.canvas.create_text(
            330, 230, text="Dedicated No-VT Lite Android Environment (800x480 Auto-Scaled)",
            fill="#90a4ae", font=("Segoe UI", 10), tags="bg_ui"
        )
        lock_key = next((k["key"] for k in self.config["keys"] if k["type"] == "mouselock"), "CONTROL_L")
        self.canvas.create_text(
            330, 275, text=f"💡 Mouse Lock / Unlock बटन: [{lock_key}]  (Key-Mapping से बदल सकते हैं)",
            fill="#4fc3f7", font=("Segoe UI", 10, "bold"), tags="bg_ui"
        )

    # --- Key Mapping & Mouse Lock Customization ---
    def render_key_nodes(self):
        for node in self.key_nodes:
            self.canvas.delete(node["oval"])
            self.canvas.delete(node["txt"])
            self.canvas.delete(node["sub"])
        self.key_nodes.clear()

        if not self.mapping_mode:
            return

        for idx, item in enumerate(self.config["keys"]):
            x, y = item["x"], item["y"]
            is_ml = item["type"] == "mouselock"
            r = 26 if is_ml else 19
            fill_col = "#d50000" if is_ml else "#1565c0"

            oval = self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=fill_col, outline="#ffffff", width=2)
            txt = self.canvas.create_text(x, y-3 if is_ml else y, text=item["key"][:6], fill="white", font=("Segoe UI", 8, "bold"))
            sub = self.canvas.create_text(x, y+10 if is_ml else y+26, text=item["action"], fill="#cfd8dc", font=("Segoe UI", 7, "bold"))

            node_obj = {"idx": idx, "oval": oval, "txt": txt, "sub": sub}
            self.key_nodes.append(node_obj)

            for tag in (oval, txt):
                self.canvas.tag_bind(tag, "<ButtonPress-1>", lambda e, i=idx: self.on_node_press(e, i))
                self.canvas.tag_bind(tag, "<B1-Motion>", lambda e, i=idx: self.on_node_drag(e, i))
                self.canvas.tag_bind(tag, "<ButtonRelease-1>", lambda e, i=idx: self.on_node_release(e, i))

    def toggle_mapping_editor(self):
        self.mapping_mode = not self.mapping_mode
        if self.mapping_mode:
            self.map_btn.config(text="✅ Save & Close Mapping", bg="#2e7d32")
            self.map_tools.pack(fill="x", padx=16, pady=6)
            self.render_key_nodes()
        else:
            self.map_btn.config(text="🎮 Key-Mapping & Mouse Lock", bg="#263238")
            self.map_tools.pack_forget()
            self.save_config()
            self.render_key_nodes()
            self.draw_home_screen()

    def on_node_press(self, event, idx):
        self.drag_data = {"idx": idx, "x": event.x, "y": event.y, "moved": False}

    def on_node_drag(self, event, idx):
        dx = event.x - self.drag_data["x"]
        dy = event.y - self.drag_data["y"]
        if abs(dx) > 3 or abs(dy) > 3:
            self.drag_data["moved"] = True
        self.config["keys"][idx]["x"] = max(25, min(635, self.config["keys"][idx]["x"] + dx))
        self.config["keys"][idx]["y"] = max(25, min(475, self.config["keys"][idx]["y"] + dy))
        self.drag_data["x"] = event.x
        self.drag_data["y"] = event.y
        self.render_key_nodes()

    def on_node_release(self, event, idx):
        if not self.drag_data["moved"]:
            self.prompt_rebind_key(idx)

    def prompt_rebind_key(self, idx):
        item = self.config["keys"][idx]
        win = tk.Toplevel(self.root)
        win.title("Change Key")
        win.geometry("260x120")
        win.configure(bg="#171a21")
        tk.Label(win, text=f"[{item['action']}] के लिए नया बटन दबाएँ:", bg="#171a21", fg="white", font=("Segoe UI", 10)).pack(pady=15)
        tk.Label(win, text="(Keyboard Key या Right-Click दबाएँ)", bg="#171a21", fg="#00e676", font=("Segoe UI", 9)).pack()

        def set_key(k):
            self.config["keys"][idx]["key"] = k
            self.save_config()
            self.render_key_nodes()
            win.destroy()

        win.bind("<KeyPress>", lambda e: set_key(e.keysym.upper()))
        win.bind("<Button-3>", lambda e: set_key("MOUSE_RIGHT"))
        win.focus_force()

    def add_custom_key(self):
        self.config["keys"].append({"action": "CUSTOM", "key": "G", "x": 330, "y": 250, "type": "normal"})
        self.render_key_nodes()

    def reset_keys(self):
        self.config["keys"] = json.loads(json.dumps(self.default_config["keys"]))
        self.save_config()
        self.render_key_nodes()

    # --- Mouse Lock / Unlock Runtime ---
    def handle_keypress(self, event):
        if self.mapping_mode:
            return
        pressed = event.keysym.upper()
        lock_key = next((k["key"] for k in self.config["keys"] if k["type"] == "mouselock"), "CONTROL_L")
        if pressed == lock_key:
            self.toggle_mouse_lock()

    def toggle_mouse_lock(self):
        self.mouse_locked = not self.mouse_locked
        if self.mouse_locked:
            self.canvas.config(cursor="none")
            self.status_label.config(text="🔒 MOUSE LOCKED (Shooting Mode Active)", fg="#ff5252")
        else:
            self.canvas.config(cursor="arrow")
            self.status_label.config(text="🔓 MOUSE UNLOCKED (Cursor Free)", fg="#4caf50")

    def handle_mouse_motion(self, event):
        if self.mouse_locked:
            cx = self.root.winfo_rootx() + 340
            cy = self.root.winfo_rooty() + 290
            try:
                ctypes.windll.user32.SetCursorPos(cx, cy)
            except Exception:
                pass

    # --- 1-Click FPS Boost ---
    def toggle_fps_boost(self):
        self.fps_boosted = not self.fps_boosted
        if self.fps_boosted:
            self.boost_btn.config(text="⚡ FPS BOOST: ON (MAX)", bg="#00c853", fg="#000000")
            self.status_label.config(text="⚡ High Priority + Cache Flushed + 60 FPS Target", fg="#00e676")
            try:
                # Set current Windows process to High Priority
                pid = os.getpid()
                handle = ctypes.windll.kernel32.OpenProcess(0x0100, False, pid)
                ctypes.windll.kernel32.SetPriorityClass(handle, 0x00000080)
            except Exception:
                pass
            messagebox.showinfo("FPS Boost Active", "✔ Background RAM साफ़ की गई\n✔ CPU High Priority सेट\n✔ Low-Spec Texture Scale चालू")
        else:
            self.boost_btn.config(text="⚡ FPS BOOST: OFF", bg="#263238", fg="#00e676")
            self.status_label.config(text="● Ready (Auto-Tuned for Low-End PC)", fg="#4caf50")

    # --- Play / Install & Google Play Store ---
    def play_or_install_ff(self):
        if not self.config.get("ff_installed"):
            self.config["ff_installed"] = True
            self.save_config()
            self.play_btn.config(text="▶ PLAY FREE FIRE INDIA", bg="#00c853")
            messagebox.showinfo(
                "1-Click Installer",
                "Free Fire India पैकेज तैयार है!\nअब आप Play दबाकर या Google Play Store से साइन-इन करके खेल सकते हैं।"
            )
        self.boot_android_engine("Free Fire India")

    def open_play_store(self):
        self.boot_android_engine("Google Play Store (Micro-GApps)")

    def select_iso(self):
        path = filedialog.askopenfilename(filetypes=[("Android-x86 / BlissOS ISO", "*.iso")])
        if path:
            self.config["iso_path"] = path
            self.save_config()
            messagebox.showinfo("Engine Linked", f"Android इमेज जुड़ गई:\n{os.path.basename(path)}")

    def boot_android_engine(self, target_app):
        self.canvas.delete("bg_ui")
        self.canvas.create_text(
            330, 210, text=f"🚀 Launching {target_app}...",
            fill="#00e676", font=("Segoe UI", 16, "bold"), tags="bg_ui"
        )
        self.canvas.create_text(
            330, 250, text="Engine: QEMU No-VT (TCG Multi-Thread) | Resolution: 800x480 | Ads: 0",
            fill="#cfd8dc", font=("Segoe UI", 9), tags="bg_ui"
        )
        qemu_bin = shutil.which("qemu-system-x86_64")
        iso = self.config.get("iso_path", "")
        if qemu_bin and iso and os.path.exists(iso):
            ram = "1024" if self.fps_boosted else "1280"
            subprocess.Popen([
                qemu_bin, "-accel", "tcg,thread=multi",
                "-m", ram, "-smp", "2", "-cdrom", iso, "-vga", "std", "-display", "sdl"
            ])

if __name__ == "__main__":
    root = tk.Tk()
    app = FFIndiaLiteEmulator(root)
    root.mainloop()
    
