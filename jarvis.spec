# Build with: pyinstaller jarvis.spec
a = Analysis(
    ["main.py"],
    datas=[("assets/jarvis.png", "assets"), ("assets/alexa.png", "assets")],
    hiddenimports=["pyttsx3.drivers", "pyttsx3.drivers.sapi5"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="JARVIS", console=True, icon="assets/icon.ico")
