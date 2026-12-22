import tkinter as tk
from PIL import Image, ImageTk, ImageDraw  # Added ImageDraw
import os
import queue
import sys
import pywinstyles

# PyInstaller unpacks bundled files into sys._MEIPASS.
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def resource_path(*parts):
    return os.path.join(BASE_DIR, *parts)

class appUi:
    def __init__(self):
        self.root = tk.Tk()
        self.bg = "#000000"
        self.root.configure(bg=self.bg)
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)

        width, height = 400, 480 # Increased height slightly for better spacing
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.root.geometry(f"{width}x{height}+{(screen_w-width)//2}+{(screen_h-height)//2}")

        try:
            pywinstyles.apply_style(self.root, style="optimised")
        except: pass
        self.root.attributes("-alpha", 0.95)

        # Assets - Pass specific border colors for Jarvis and Alexa
        self.jarvis_img = self.load_icon(resource_path("assets", "jarvis.png"), (120, 120), border_color="#00FFFF")
        self.alexa_img = self.load_icon(resource_path("assets", "alexa.png"), (120, 120), border_color="#BB86FC")

        self.chat_history = []
        self.ui_queue = queue.Queue()
        
        self.offset_x = 0
        self.offset_y = 0
        self.root.bind("<Button-1>", self.start_move)
        self.root.bind("<B1-Motion>", self.move)

        self.build_ui()
        self.root.after(100, self.process_queue)

    def load_icon(self, path, size, border_color="#00FFFF", border_width=4):
        """Creates a circular image with a border."""
        try:
            # 1. Open and resize image
            img = Image.open(path).convert("RGBA")
            img = img.resize(size, Image.Resampling.LANCZOS)

            # 2. Create a circular mask
            mask = Image.new("L", size, 0)
            draw_mask = ImageDraw.Draw(mask)
            draw_mask.ellipse((0, 0) + size, fill=255)

            # 3. Apply mask to the image (Circular crop)
            output = Image.new("RGBA", size, (0, 0, 0, 0))
            output.paste(img, (0, 0), mask=mask)

            # 4. Draw the border
            draw_border = ImageDraw.Draw(output)
            # Inset the border slightly so it's not cut off at the edges
            margin = border_width // 2
            draw_border.ellipse(
                [margin, margin, size[0] - margin, size[1] - margin],
                outline=border_color,
                width=border_width
            )

            return ImageTk.PhotoImage(output)
        except Exception as e:
            print(f"Error loading image: {e}")
            return None

    def build_ui(self):
        # 1. Avatar Display
        self.avatar_label = tk.Label(self.root, image=self.jarvis_img, bg=self.bg)
        self.avatar_label.pack(pady=(30, 10)) # Added more top padding

        # 2. Model Title
        self.model_title = tk.Label(self.root, text="JARVIS SYSTEM", fg="#00FFFF", bg=self.bg, font=("Segoe UI", 14, "bold"))
        self.model_title.pack()

        # 3. Status
        self.status_var = tk.StringVar(value="Online")
        self.status_label = tk.Label(self.root, textvariable=self.status_var, fg="#00FF88", bg=self.bg, font=("Segoe UI", 10))
        self.status_label.pack(pady=5)

        # 4. Chat Container
        self.chat_frame = tk.Frame(self.root, bg=self.bg)
        self.chat_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.chat_labels = []
        self.fade_colors = ["#FFFFFF", "#AAAAAA", "#777777", "#444444"]
        
        for i in range(4):
            lbl = tk.Label(self.chat_frame, text="", fg=self.fade_colors[i], bg=self.bg, 
                           font=("Segoe UI", 10), wraplength=350, justify="center")
            lbl.pack(side="top", pady=3)
            self.chat_labels.append(lbl)

        # 5. Developer Line
        dev_line = tk.Label(self.root, text="Developer: Shahbaz Musheer | @shahbazmusheer",
                           fg="#7E7D7D", bg=self.bg, font=("Segoe UI", 10))
        dev_line.pack(side="bottom", pady=10)

        # Close button
        close_btn = tk.Label(self.root, text="✕", fg="#FF4444", bg=self.bg, font=("Segoe UI", 12, "bold"), cursor="hand2")
        close_btn.place(relx=1.0, x=-15, y=15, anchor="ne")
        close_btn.bind("<Button-1>", lambda e: self.root.destroy())

    def update_chat(self, text, isAlexa):
        if isAlexa:
            if self.alexa_img: self.avatar_label.config(image=self.alexa_img)
            self.model_title.config(text="ALEXA", fg="#BB86FC")
        else:
            if self.jarvis_img: self.avatar_label.config(image=self.jarvis_img)
            self.model_title.config(text="JARVIS", fg="#00FFFF")

        self.chat_history.insert(0, text)
        if len(self.chat_history) > 4:
            self.chat_history.pop()

        for i in range(len(self.chat_history)):
            self.chat_labels[i].config(text=self.chat_history[i])
        
        for i in range(len(self.chat_history), 4):
            self.chat_labels[i].config(text="")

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
        except: pass
        self.root.after(100, self.process_queue)

    def update_status(self, text):
        self.ui_queue.put(("status", text))

    def update_heard(self, text, isAlexa=False):
        self.ui_queue.put(("chat", f"You: {text}", isAlexa))

    def add_ai_response(self, text, isAlexa):
        prefix = "Alexa: " if isAlexa else "Jarvis: "
        self.ui_queue.put(("chat", f"{prefix}{text}", isAlexa))

    def start_move(self, event):
        self.offset_x, self.offset_y = event.x, event.y
    def move(self, event):
        self.root.geometry(f"+{event.x_root - self.offset_x}+{event.y_root - self.offset_y}")
    def run(self): self.root.mainloop()
    def exit(self): self.ui_queue.put(("exit",))  # safe from any thread