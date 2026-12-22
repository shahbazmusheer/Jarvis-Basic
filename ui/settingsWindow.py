"""Window for editing assistant profiles and app options."""
import copy
import os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from core import settings, stt

AUTOMATIC = "Automatic"
COLORS = (("accent", "Accent colour"), ("background", "Background"), ("text_color", "Text colour"))


class SettingsWindow:
    def __init__(self, parent, voices, on_preview, on_saved):
        self.voices = voices  # [(id, name)]
        self.on_preview = on_preview
        self.on_saved = on_saved
        self.draft = copy.deepcopy(settings.get())  # nothing changes until Save
        self.index = 0

        self.window = tk.Toplevel(parent)
        self.window.title("Jarvis settings")
        self.window.attributes("-topmost", True)  # the main window is topmost too
        self.window.resizable(False, False)

        tabs = ttk.Notebook(self.window)
        tabs.pack(fill="both", expand=True, padx=8, pady=8)
        profiles_tab, general_tab = ttk.Frame(tabs, padding=8), ttk.Frame(tabs, padding=8)
        tabs.add(profiles_tab, text="Profiles")
        tabs.add(general_tab, text="General")
        self._build_profiles(profiles_tab)
        self._build_general(general_tab)

        buttons = ttk.Frame(self.window, padding=(8, 0, 8, 8))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Save", command=self.save).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=self.window.destroy).pack(side="right", padx=6)
        self._show(0)

    # --- Profiles tab ---
    def _build_profiles(self, tab):
        side = ttk.Frame(tab)
        side.pack(side="left", fill="y", padx=(0, 10))
        self.listbox = tk.Listbox(side, height=14, width=18, exportselection=False)
        self.listbox.pack(fill="y", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self._select)
        ttk.Button(side, text="New profile", command=self.add).pack(fill="x", pady=(6, 2))
        ttk.Button(side, text="Delete", command=self.delete).pack(fill="x")

        form = ttk.Frame(tab)
        form.pack(side="left", fill="both", expand=True)
        self.vars = {key: tk.StringVar(self.window) for key in
                     ("name", "wake_words", "voice", "avatar", "accent", "background",
                      "text_color", "greeting", "personality")}
        self.rate = tk.IntVar(self.window)
        self.volume = tk.DoubleVar(self.window)
        row = 0

        def add_row(label, widget, extra=None):
            nonlocal row
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2, padx=(0, 8))
            widget.grid(row=row, column=1, sticky="ew", pady=2)
            if extra:
                extra.grid(row=row, column=2, padx=(6, 0))
            row += 1

        add_row("Name", ttk.Entry(form, textvariable=self.vars["name"], width=42))
        add_row("Wake words (comma separated)",
                ttk.Entry(form, textvariable=self.vars["wake_words"]))
        add_row("Voice", ttk.Combobox(
            form, textvariable=self.vars["voice"], state="readonly",
            values=[AUTOMATIC] + [name for _, name in self.voices]))
        add_row("Speed", tk.Scale(form, variable=self.rate, from_=80, to=250, orient="horizontal"))
        add_row("Volume", tk.Scale(form, variable=self.volume, from_=0, to=1, resolution=0.05,
                                   orient="horizontal"))

        self.swatches = {}
        for key, label in COLORS:
            self.swatches[key] = tk.Button(form, width=3, command=lambda k=key: self.pick_color(k))
            add_row(label, ttk.Entry(form, textvariable=self.vars[key]), self.swatches[key])
            self.vars[key].trace_add("write", lambda *_, k=key: self._paint(k))

        add_row("Picture", ttk.Entry(form, textvariable=self.vars["avatar"]),
                ttk.Button(form, text="Browse", command=self.pick_avatar))
        add_row("Start-up greeting", ttk.Entry(form, textvariable=self.vars["greeting"]))
        add_row("Personality (AI answers)", ttk.Entry(form, textvariable=self.vars["personality"]))
        ttk.Button(form, text="Test voice", command=self.preview).grid(
            row=row, column=1, sticky="w", pady=(8, 0))
        form.columnconfigure(1, weight=1)

    def _paint(self, key):
        try:
            self.swatches[key].configure(bg=self.vars[key].get())
        except tk.TclError:
            pass  # half-typed colour

    def pick_color(self, key):
        try:
            _, chosen = colorchooser.askcolor(self.vars[key].get(), parent=self.window)
        except tk.TclError:
            _, chosen = colorchooser.askcolor(parent=self.window)
        if chosen:
            self.vars[key].set(chosen)

    def pick_avatar(self):
        path = filedialog.askopenfilename(
            parent=self.window, filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.gif")])
        if path:
            self.vars["avatar"].set(path)

    def _read(self):
        """Copy the form into the selected draft profile."""
        profile = self.draft.profiles[self.index]
        for key in ("name", "avatar", "accent", "background", "text_color",
                    "greeting", "personality"):
            setattr(profile, key, self.vars[key].get().strip())
        words = self.vars["wake_words"].get().split(",")
        profile.wake_words = [" ".join(w.lower().split()) for w in words if w.strip()]
        chosen = self.vars["voice"].get()
        if chosen != self._shown_voice:  # keep a voice that is missing on this PC
            profile.voice = next((i for i, name in self.voices if name == chosen), "")
        profile.rate = int(self.rate.get())
        profile.volume = round(float(self.volume.get()), 2)
        return profile

    def _show(self, index):
        self.index = index
        profile = self.draft.profiles[index]
        self.listbox.delete(0, "end")
        for item in self.draft.profiles:
            self.listbox.insert("end", item.name)
        self.listbox.selection_set(index)
        for key in ("name", "avatar", "accent", "background", "text_color",
                    "greeting", "personality"):
            self.vars[key].set(getattr(profile, key))
        self.vars["wake_words"].set(", ".join(profile.wake_words))
        self._shown_voice = next((n for i, n in self.voices if i == profile.voice), AUTOMATIC)
        self.vars["voice"].set(self._shown_voice)
        self.rate.set(profile.rate)
        self.volume.set(profile.volume)

    def _select(self, _event):
        selection = self.listbox.curselection()
        if selection and selection[0] != self.index:
            self._read()
            self._show(selection[0])

    def add(self):
        self._read()
        self.draft.profiles.append(settings.new_profile(len(self.draft.profiles) + 1))
        self._show(len(self.draft.profiles) - 1)

    def delete(self):
        if len(self.draft.profiles) == 1:
            messagebox.showinfo("Jarvis", "Keep at least one profile.", parent=self.window)
            return
        name = self.draft.profiles[self.index].name
        if messagebox.askyesno("Jarvis", f"Delete {name}?", parent=self.window):
            del self.draft.profiles[self.index]
            self._show(max(0, self.index - 1))

    def preview(self):
        if self.on_preview:
            self.on_preview(copy.deepcopy(self._read()))

    # --- General tab ---
    def _build_general(self, tab):
        self.general = {}
        row = 0
        for key, label in (("user_name", "Your name"), ("city", "Your city (for weather)"),
                           ("ollama_model", "Local AI model (Ollama)"),
                           ("speech_model", "Speech model folder (empty = default)")):
            variable = tk.StringVar(self.window, getattr(self.draft, key))
            ttk.Label(tab, text=label).grid(row=row, column=0, sticky="w", pady=3, padx=(0, 8))
            ttk.Entry(tab, textvariable=variable, width=44).grid(row=row, column=1, sticky="ew")
            self.general[key] = variable
            row += 1

        for key, label in (
            ("memory_enabled", "Remember conversations on this computer"),
            ("online_speech", "ONLINE: Google speech recognition (sends your audio to Google)"),
            ("use_gemini", "ONLINE: Gemini AI answers (needs GEMINI_API_KEY in .env)"),
            ("online_info", "ONLINE: news, weather and web search for answers"),
        ):
            variable = tk.BooleanVar(self.window, getattr(self.draft, key))
            ttk.Checkbutton(tab, text=label, variable=variable).grid(
                row=row, column=0, columnspan=2, sticky="w", pady=3)
            self.general[key] = variable
            row += 1

    def save(self):
        self._read()
        for key, variable in self.general.items():
            value = variable.get()
            setattr(self.draft, key, value.strip() if isinstance(value, str) else value)
        try:
            settings.save(self.draft)
        except (ValueError, OSError) as e:
            messagebox.showerror("Not saved", str(e), parent=self.window)
            return

        warnings = []
        unknown = stt.unknown_words([w for p in self.draft.profiles for w in p.wake_words])
        if unknown and not self.draft.online_speech:
            warnings.append("The offline speech model does not know these wake words, so it "
                            f"will not hear them: {', '.join(unknown)}")
        if self.draft.use_gemini and not os.getenv("GEMINI_API_KEY"):
            warnings.append("Gemini is on, but GEMINI_API_KEY is not set in .env.")
        if warnings:
            messagebox.showwarning("Saved, but check this", "\n\n".join(warnings),
                                   parent=self.window)
        self.on_saved()
        self.window.destroy()
