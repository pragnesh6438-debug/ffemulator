import tkinter as tk
from tkinter import messagebox, filedialog
import json
import os
import subprocess
import shutil
import ctypes
import webbrowser
import urllib.request
import threading

CONFIG_FILE = "ff_emu_config.json"
LITE_ANDROID_URL = "https://sourceforge.net"
LITE_ANDROID_FILENAME = "android-x86-7.1-lite.iso"

class FFIndiaLiteEmulator:
    def __init__(self, root):
        self.root = root
        self.root.title("FF India LiteEmu — No-VT Edition (Ad-Free)")
        self.root.geometry("960x580")
        self.root.configure(bg="#0f1115")

        self.mapping_mode = False
        self.mouse_locked = False
        self.fps_boosted = False
        self.is_fullscreen = False
        self.is_downloading = False
        self.active_drag = None
        self.key_nodes = []

        self.default_config = {
            "iso_path": "",
            "qemu_path": "",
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
        self.auto_detect_engine()

        self.build_ui()
        self.render_key_nodes()
        self.root.bind("<KeyPress>", self.handle_keypress)
        self.root.bind("<Motion>", self.handle_mouse_motion)
        self.root.bind("<F11>", lambda e: self.toggle_fullscreen())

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

    def auto_detect_engine(self):
        qemu = shutil.which("qemu-system-x86_64") or shutil.which("qemu-system-i386")
        if not qemu:
            common_paths = [
                r"C:\Program Files\qemu\qemu-system-x86_64.exe",
                r"C:\Program Files (x86)\qemu\qemu-system-x86_64.exe"
            ]
            for p in common_paths:
                if os.path.exists(p):
                    qemu = p
                    break
        if qemu:
            self.config["qemu_path"] = qemu

        if not self.config.get("iso_path") or not os.path.exists(self.config["iso_path"]):
            for file in os.listdir("."):
                if file.lower().endswith(".iso"):
                    self.config["iso_path"] = os.path.abspath(file)
                    break
        self.save_config()

    def build_ui(self):
        top_bar = tk.Frame(self.root, bg="#171a21", height=48)
        top_bar.pack(fill="x")
        tk.Label(
            top_bar, text="🔥 FF India LiteEmu  |  No-VT Edition",
            bg="#171a21", fg="#ff9800", font=("Segoe UI", 12, "bold")
        ).pack(side="left", padx=16, pady=10)

        self.fs_btn = tk.Button(
            top_bar, text="⛶ Full Screen (F11)", command=self.toggle_fullscreen,
            bg="#263238", fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4, cursor="hand2"
        )
        self.fs_btn.pack(side="right", padx=12, pady=8)

        self.status_label = tk.Label(
            top_bar, text="● Ready", bg="#171a21", fg="#4caf50", font=("Segoe UI", 9, "bold")
        )
        self.status_label.pack(side="right", padx=8)

        body = tk.Frame(self.root, bg="#0f1115")
        body.pack(fill="both", expand=True, padx=10, pady=10)

        screen_box = tk.Frame(body, bg="#000000")
        screen_box.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(screen_box, bg="#12151c", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Global Canvas Drag Bindings for Smooth Unlimited Movement
        self.canvas.bind("<ButtonPress-1>", self.on_canvas_press)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)

        self.draw_home_screen()

        sidebar = tk.Frame(body, bg="#171a21", width=245)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        sidebar.pack_propagate(False)

        self.play_btn = tk.Button(
            sidebar, text="▶ PLAY FREE FIRE INDIA", command=lambda: self.boot_android_engine("Free Fire India"),
            bg="#ff6d00", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=12, cursor="hand2"
        )
        self.play_btn.pack(fill="x", padx=14, pady=(16, 6))

        self.playstore_btn = tk.Button(
            sidebar, text="🛍 Google Play Store (Sign-In)", command=lambda: self.boot_android_engine("Google Play Store"),
            bg="#1e88e5", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=10, cursor="hand2"
        )
        self.playstore_btn.pack(fill="x", padx=14, pady=6)

        self.map_btn = tk.Button(
            sidebar, text="🎮 Key-Mapping & Mouse Lock", command=self.toggle_mapping_editor,
            bg="#263238", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=10, cursor="hand2"
        )
        self.map_btn.pack(fill="x", padx=14, pady=6)

        self.boost_btn = tk.Button(
            sidebar, text="⚡ FPS BOOST: OFF", command=self.toggle_fps_boost,
            bg="#263238", fg="#00e676", font=("Segoe UI", 10, "bold"), relief="flat", pady=10, cursor="hand2"
        )
        self.boost_btn.pack(fill="x", padx=14, pady=6)

        self.map_tools = tk.Frame(sidebar, bg="#1e242d")
        tk.Label(
            self.map_tools, text="• बटन बदलें: गोले पर Click करें\n• जगह बदलें: कहीं भी Drag करें",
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

        self.dl_btn = tk.Button(
            sidebar, text="⬇ Auto-Download Lite Android OS", command=self.start_android_download,
            bg="#00695c", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", pady=8, cursor="hand2"
        )
        self.dl_btn.pack(side="bottom", fill="x", padx=14, pady=(4, 14))

    def draw_home_screen(self):
        self.canvas.delete("bg_ui")
        self.canvas.create_text(
            340, 180, text="FREE FIRE INDIA", fill="#ff9800",
            font=("Segoe UI", 28, "bold"), tags="bg_ui"
        )
        lock_key = next((k["key"] for k in self.config["keys"] if k["type"] == "mouselock"), "CONTROL_L")
        self.canvas.create_text(
            340, 225, text=f"Mouse Lock: [{lock_key}]   |   Full Screen: [F11]",
            fill="#4fc3f7", font=("Segoe UI", 10, "bold"), tags="bg_ui"
        )

        qemu_ok = bool(self.config.get("qemu_path") and os.path.exists(self.config["qemu_path"]))
        iso_ok = bool(self.config.get("iso_path") and os.path.exists(self.config["iso_path"]))
        q_txt = "✔ Engine Ready" if qemu_ok else "❌ QEMU Engine Missing (Click Play to Install)"
        i_txt = f"✔ Lite Android OS Ready ({os.path.basename(self.config['iso_path'])})" if iso_ok else "❌ Lite Android OS Missing (Click Green Download Button Below)"

        self.canvas.create_text(340, 290, text=q_txt, fill="#00e676" if qemu_ok else "#ff5252", font=("Segoe UI", 10, "bold"), tags="bg_ui")
        self.canvas.create_text(340, 318, text=i_txt, fill="#00e676" if iso_ok else "#ff5252", font=("Segoe UI", 10, "bold"), tags="bg_ui")

    # --- Full Screen Mode ---
    def toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        self.root.attributes("-fullscreen", self.is_fullscreen)
        if self.is_fullscreen:
            self.fs_btn.config(text="🗗 Exit Full Screen (F11)", bg="#d84315")
        else:
            self.fs_btn.config(text="⛶ Full Screen (F11)", bg="#263238")

    # --- Built-in Lite Android OS Downloader ---
    def start_android_download(self):
        if self.is_downloading:
            return
        if os.path.exists(LITE_ANDROID_FILENAME):
            self.config["iso_path"] = os.path.abspath(LITE_ANDROID_FILENAME)
            self.save_config()
            self.draw_home_screen()
            messagebox.showinfo("Ready", "Lite Android OS पहले से डाउनलोड और सेट है!")
            return

        ans = messagebox.askyesno(
            "Download Lite Android OS",
            "यह बिना Virtualization (No-VT) वाले लैपटॉप के लिए सबसे हल्का Android OS (Android 7.1 Lite + Play Store, ~650 MB) सीधे डाउनलोड करके सेट कर देगा।\n\nक्या डाउनलोड शुरू करें?"
        )
        if not ans:
            return

        self.is_downloading = True
        self.dl_btn.config(text="⏳ Downloading OS... 0%", state="disabled")
        threading.Thread(target=self.download_worker, daemon=True).start()

    def download_worker(self):
        try:
            def progress(block_num, block_size, total_size):
                if total_size > 0:
                    pct = min(100, int(block_num * block_size * 100 / total_size))
                    self.root.after(0, lambda: self.dl_btn.config(text=f"⏳ Downloading OS... {pct}%"))

            urllib.request.urlretrieve(LITE_ANDROID_URL, LITE_ANDROID_FILENAME, reporthook=progress)
            self.config["iso_path"] = os.path.abspath(LITE_ANDROID_FILENAME)
            self.save_config()
            self.root.after(0, self.on_download_complete)
        except Exception as e:
            self.root.after(0, lambda: self.on_download_error(str(e)))

    def on_download_complete(self):
        self.is_downloading = False
        self.dl_btn.config(text="✔ Lite Android OS Ready", state="normal", bg="#2e7d32")
        self.draw_home_screen()
        messagebox.showinfo("Success", "Lite Android OS डाउनलोड हो गया है! अब आप Play दबाकर गेम चला सकते हैं।")

    def on_download_error(self, err):
        self.is_downloading = False
        self.dl_btn.config(text="⬇ Auto-Download Lite Android OS", state="normal")
        messagebox.showerror("Download Error", f"डाउनलोड में समस्या आई:\n{err}\n\nइंटरनेट चेक करके दोबारा प्रयास करें।")

    # --- Smooth Ultra-Responsive Key Mapping & Drag System ---
    def render_key_nodes(self):
        self.canvas.delete("key_node")
        self.key_nodes.clear()

        if not self.mapping_mode:
            return

        for idx, item in enumerate(self.config["keys"]):
            x, y = item["x"], item["y"]
            is_ml = item["type"] == "mouselock"
            r = 28 if is_ml else 21
            fill_col = "#d50000" if is_ml else "#1565c0"
            group_tag = f"node_{idx}"

            oval = self.canvas.create_oval(
                x-r, y-r, x+r, y+r, fill=fill_col, outline="#ffffff", width=2,
                tags=("key_node", group_tag)
            )
            txt = self.canvas.create_text(
                x, y-3 if is_ml else y, text=item["key"][:6], fill="white",
                font=("Segoe UI", 8, "bold"), tags=("key_node", group_tag)
            )
            sub = self.canvas.create_text(
                x, y+11 if is_ml else y+28, text=item["action"], fill="#cfd8dc",
                font=("Segoe UI", 7, "bold"), tags=("key_node", group_tag)
            )

            self.key_nodes.append({"idx": idx, "r": r, "oval": oval, "txt": txt, "sub": sub, "tag": group_tag})

    def toggle_mapping_editor(self):
        self.mapping_mode = not self.mapping_mode
        if self.mapping_mode:
            self.map_btn.config(text="✅ Save & Close Mapping", bg="#2e7d32")
            self.map_tools.pack(fill="x", padx=14, pady=6)
            self.render_key_nodes()
        else:
            self.map_btn.config(text="🎮 Key-Mapping & Mouse Lock", bg="#263238")
            self.map_tools.pack_forget()
            self.save_config()
            self.render_key_nodes()
            self.draw_home_screen()

    def on_canvas_press(self, event):
        if not self.mapping_mode:
            return
        # Find nearest key node within hit radius
        for node in reversed(self.key_nodes):
            idx = node["idx"]
            kx = self.config["keys"][idx]["x"]
            ky = self.config["keys"][idx]["y"]
            r = node["r"] + 6
            if (event.x - kx) ** 2 + (event.y - ky) ** 2 <= r ** 2:
                self.active_drag = {
                    "idx": idx,
                    "tag": node["tag"],
                    "oval": node["oval"],
                    "last_x": event.x,
                    "last_y": event.y,
                    "moved": False
                }
                self.canvas.tag_raise(node["tag"])
                self.canvas.itemconfig(node["oval"], outline="#00e676", width=3)
                break

    def on_canvas_drag(self, event):
        if not self.mapping_mode or not self.active_drag:
            return
        idx = self.active_drag["idx"]
        cw = max(200, self.canvas.winfo_width())
        ch = max(200, self.canvas.winfo_height())

        target_x = max(25, min(cw - 25, event.x))
        target_y = max(25, min(ch - 25, event.y))

        dx = target_x - self.config["keys"][idx]["x"]
        dy = target_y - self.config["keys"][idx]["y"]

        if abs(dx) > 1 or abs(dy) > 1:
            self.active_drag["moved"] = True
            self.canvas.move(self.active_drag["tag"], dx, dy)
            self.config["keys"][idx]["x"] = target_x
            self.config["keys"][idx]["y"] = target_y

    def on_canvas_release(self, event):
        if not self.mapping_mode or not self.active_drag:
            return
        idx = self.active_drag["idx"]
        moved = self.active_drag["moved"]
        self.canvas.itemconfig(self.active_drag["oval"], outline="#ffffff", width=2)
        self.active_drag = None

        if moved:
            self.save_config()
        else:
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
        self.config["keys"].append({"action": "CUSTOM", "key": "G", "x": 340, "y": 250, "type": "normal"})
        self.save_config()
        self.render_key_nodes()

    def reset_keys(self):
        self.config["keys"] = json.loads(json.dumps(self.default_config["keys"]))
        self.save_config()
        self.render_key_nodes()

    # --- Mouse Lock / Unlock ---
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
            self.status_label.config(text="🔒 MOUSE LOCKED", fg="#ff5252")
        else:
            self.canvas.config(cursor="arrow")
            self.status_label.config(text="🔓 MOUSE UNLOCKED", fg="#4caf50")

    def handle_mouse_motion(self, event):
        if self.mouse_locked:
            cx = self.root.winfo_rootx() + (self.canvas.winfo_width() // 2)
            cy = self.root.winfo_rooty() + (self.canvas.winfo_height() // 2)
            try:
                ctypes.windll.user32.SetCursorPos(cx, cy)
            except Exception:
                pass

    # --- 1-Click FPS Boost ---
    def toggle_fps_boost(self):
        self.fps_boosted = not self.fps_boosted
        if self.fps_boosted:
            self.boost_btn.config(text="⚡ FPS BOOST: ON (MAX)", bg="#00c853", fg="#000000")
            self.status_label.config(text="⚡ MAX FPS MODE ACTIVE", fg="#00e676")
            try:
                pid = os.getpid()
                handle = ctypes.windll.kernel32.OpenProcess(0x0100, False, pid)
                ctypes.windll.kernel32.SetPriorityClass(handle, 0x00000080)
            except Exception:
                pass
        else:
            self.boost_btn.config(text="⚡ FPS BOOST: OFF", bg="#263238", fg="#00e676")
            self.status_label.config(text="● Ready", fg="#4caf50")

    # --- Boot Android Engine ---
    def boot_android_engine(self, target_app):
        self.auto_detect_engine()
        qemu_bin = self.config.get("qemu_path", "")
        iso = self.config.get("iso_path", "")

        if not qemu_bin or not os.path.exists(qemu_bin):
            ans = messagebox.askyesno(
                "QEMU Engine Missing",
                "असली Android विंडो चलाने के लिए Windows 10 में 'QEMU' इंस्टॉल होना ज़रूरी है।\n\nक्या अभी QEMU डाउनलोड पेज खोलें?"
            )
            if ans:
                webbrowser.open("https://weilnetz.de")
            return

        if not iso or not os.path.exists(iso):
            messagebox.showinfo(
                "Lite Android OS Missing",
                "नीचे हरे रंग के '⬇ Auto-Download Lite Android OS' बटन पर क्लिक करें—यह अपने-आप सबसे हल्का Android OS डाउनलोड करके जोड़ देगा।"
            )
            return

        self.canvas.delete("bg_ui")
        self.canvas.create_text(
            340, 220, text=f"🚀 Running {target_app} (No-VT Mode)...",
            fill="#00e676", font=("Segoe UI", 16, "bold"), tags="bg_ui"
        )
        self.canvas.create_text(
            340, 260, text="Tip: Android विंडो में Full-Screen करने के लिए Ctrl + Alt + F दबाएँ",
            fill="#4fc3f7", font=("Segoe UI", 10, "bold"), tags="bg_ui"
        )

        ram = "1024" if self.fps_boosted else "1536"
        cmd = [
            qemu_bin,
            "-accel", "tcg,thread=multi",
            "-m", ram,
            "-smp", "2",
            "-cdrom", iso,
            "-vga", "std",
            "-display", "sdl",
            "-net", "nic",
            "-net", "user"
        ]
        if self.is_fullscreen:
            cmd.append("-full-screen")

        subprocess.Popen(cmd)

if __name__ == "__main__":
    root = tk.Tk()
    app = FFIndiaLiteEmulator(root)
    root.mainloop()
    
