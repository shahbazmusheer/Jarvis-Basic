import os
import queue
import sys
import tkinter as tk

from PIL import Image, ImageDraw, ImageFont, ImageTk

from core import settings
from ui.settingsWindow import SettingsWindow
from ui.theme import blend

# PyInstaller unpacks bundled files into sys._MEIPASS.
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILT_IN_AVATARS = {"jarvis": "jarvis.png", "alexa": "alexa.png"}


def resource_path(*parts):
    return os.path.join(BASE_DIR, *parts)


class appUi:
    def __init__(self, voices=(), on_preview=None):
        self.voices = list(voices)
        self.on_preview = on_preview
        self.settings_window = None

        self.root = tk.Tk()
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)

        width, height = 400, 480
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.root.geometry(f"{width}x{height}+{(screen_w-width)//2}+{(screen_h-height)//2}")

        try:
            import pywinstyles  # optional window styling on Windows
            pywinstyles.apply_style(self.root, style="optimised")
        except Exception:
            pass
        self.root.attributes("-alpha", 0.95)

        self.chat_history = []
        self.ui_queue = queue.Queue()
        self.profile = settings.get().profiles[0]
        self.avatar = None

        self.offset_x = 0
        self.offset_y = 0
        self.root.bind("<Button-1>", self.start_move)
        self.root.bind("<B1-Motion>", self.move)

        self.build_ui()
        self.apply_profile(self.profile)
        self.root.after(100, self.process_queue)

    def load_avatar(self, profile, size=(120, 120), border_width=4):
        """A circular picture with a border: the chosen file, built-in, or initial."""
        path = profile.avatar
        if not path and profile.id in BUILT_IN_AVATARS:
            path = resource_path("assets", BUILT_IN_AVATARS[profile.id])

        output = Image.new("RGBA", size, (0, 0, 0, 0))
        picture = None
        if path:
            try:
                picture = Image.open(path).convert("RGBA").resize(size, Image.Resampling.LANCZOS)
            except Exception as e:
                print(f"Error loading image: {e}")

        draw = ImageDraw.Draw(output)
        if picture:
            mask = Image.new("L", size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0) + size, fill=255)
            output.paste(picture, (0, 0), mask=mask)
        else:
            try:
                font = ImageFont.truetype("segoeuib.ttf", size[1] // 2)
            except OSError:
                font = ImageFont.load_default()
            draw.text((size[0] / 2, size[1] / 2), profile.name[:1].upper(),
                      fill=profile.accent, font=font, anchor="mm")

        margin = border_width // 2
        draw.ellipse([margin, margin, size[0] - margin, size[1] - margin],
                     outline=profile.accent, width=border_width)
        return ImageTk.PhotoImage(output)

    def build_ui(self):
        self.avatar_label = tk.Label(self.root)
        self.avatar_label.pack(pady=(30, 10))

        self.model_title = tk.Label(self.root, font=("Segoe UI", 14, "bold"))
        self.model_title.pack()

        self.status_var = tk.StringVar(value="Online")
        self.status_label = tk.Label(self.root, textvariable=self.status_var,
                                     font=("Segoe UI", 10), wraplength=360)
        self.status_label.pack(pady=5)

        self.chat_frame = tk.Frame(self.root)
        self.chat_frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.chat_labels = []
        for _ in range(4):
            label = tk.Label(self.chat_frame, font=("Segoe UI", 10), wraplength=350,
                             justify="center")
            label.pack(side="top", pady=3)
            self.chat_labels.append(label)

        self.dev_line = tk.Label(self.root, text="Developer: Shahbaz Musheer | @shahbazmusheer",
                                 font=("Segoe UI", 10))
        self.dev_line.pack(side="bottom", pady=10)

        self.close_btn = tk.Label(self.root, text="✕", fg="#FF4444",
                                  font=("Segoe UI", 12, "bold"), cursor="hand2")
        self.close_btn.place(relx=1.0, x=-15, y=15, anchor="ne")
        self.close_btn.bind("<Button-1>", lambda e: self.root.destroy())

        self.settings_btn = tk.Label(self.root, text="⚙", font=("Segoe UI", 14), cursor="hand2")
        self.settings_btn.place(x=15, y=12, anchor="nw")
        self.settings_btn.bind("<Button-1>", lambda e: self.open_settings())

    def apply_profile(self, profile):
        """Show this profile's name, picture and colours."""
        self.profile = profile
        background = profile.background
        for widget in (self.root, self.chat_frame, self.avatar_label, self.model_title,
                       self.status_label, self.dev_line, self.close_btn, self.settings_btn,
                       *self.chat_labels):
            widget.configure(bg=background)

        self.avatar = self.load_avatar(profile)  # keep a reference or Tk drops it
        self.avatar_label.configure(image=self.avatar)
        self.model_title.configure(text=profile.name.upper(), fg=profile.accent)
        self.status_label.configure(fg=profile.accent)
        self.settings_btn.configure(fg=profile.accent)
        self.dev_line.configure(fg=blend(profile.text_color, background, 0.5))
        for index, label in enumerate(self.chat_labels):
            label.configure(fg=blend(profile.text_color, background, index * 0.22))

    def open_settings(self):
        if self.settings_window and self.settings_window.window.winfo_exists():
            self.settings_window.window.lift()
            return
        self.settings_window = SettingsWindow(
            self.root, self.voices, self.on_preview,
            on_saved=lambda: self.apply_profile(settings.get().profile(self.profile.id)),
        )

    def update_chat(self, text, profile):
        if profile != self.profile:
            self.apply_profile(profile)
        self.chat_history.insert(0, text)
        del self.chat_history[4:]
        for index, label in enumerate(self.chat_labels):
            label.config(text=self.chat_history[index] if index < len(self.chat_history) else "")

    def process_queue(self):
        try:
            while not self.ui_queue.empty():
                msg = self.ui_queue.get_nowait()
                if msg[0] == "chat":
                    self.update_chat(msg[1], msg[2])
                elif msg[0] == "exit":
                    self.root.destroy()
                    return
                elif msg[0] == "status":
                    self.status_var.set(msg[1])
        except Exception as e:
            print(f"UI update failed: {e!r}")
        self.root.after(100, self.process_queue)

    def update_status(self, text):
        self.ui_queue.put(("status", text))

    def update_heard(self, text, profile):
        self.ui_queue.put(("chat", f"You: {text}", profile))

    def add_ai_response(self, text, profile):
        self.ui_queue.put(("chat", f"{profile.name}: {text}", profile))

    def start_move(self, event):
        self.offset_x, self.offset_y = event.x, event.y

    def move(self, event):
        self.root.geometry(f"+{event.x_root - self.offset_x}+{event.y_root - self.offset_y}")

    def run(self):
        self.root.mainloop()

    def exit(self):
        self.ui_queue.put(("exit",))  # safe from any thread
