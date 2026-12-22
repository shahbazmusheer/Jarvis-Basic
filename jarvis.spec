# Build with: pyinstaller jarvis.spec
from PyInstaller.utils.hooks import collect_all

datas = [("assets/jarvis.png", "assets"), ("assets/alexa.png", "assets")]
binaries = []
hiddenimports = ["pyttsx3.drivers", "pyttsx3.drivers.sapi5"]
for package in ("vosk", "fastembed", "onnxruntime", "tokenizers"):
    found = collect_all(package)
    datas += found[0]
    binaries += found[1]
    hiddenimports += found[2]

a = Analysis(["main.py"], datas=datas, binaries=binaries, hiddenimports=hiddenimports)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="JARVIS", console=True, icon="assets/icon.ico")
