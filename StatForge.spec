from pathlib import Path
import hashlib
templates = []
for name, digest in {'1_箱线图_多列对比.csv': 'c53adeb38820d4b5025dc2c676a101b117df0331cc16b75a2d04cd2fd5140d91', '2_单值图_双层分组.csv': '29141cc62194d04ef2f4a9be5b7011106cda798bfb5ef9a4d8ecccad0fb62b24', '3_过程能力_带规格.csv': '941e9243127e30b7e320db8b2849a54632d6096371847352606c68961ec6e665', '4A_SPC控制图_单值.csv': 'ee6079aa94c85bff42d4f7d433ac14a5cd67028f392eb64f918639733e01023d', '4B_SPC控制图_子组.csv': '868ab7079ad08db2603b6f6279b1a7fa932f90d74f00296dc13fb248d8479508', '5_测量系统GRR.csv': '0a2d4cd7fe15f74fb9b6a05eb79cf1ffcdf124c4d66db36230424b5464006793', '6_柏拉图.csv': '64ec5152b0306172e0f9bb220651dd2dc13891c37a3e9814da3e0411da9e42f5', '7_单因素方差分析.csv': 'e7e84699e268c6f0cd510153acbfd93bc095e33539917c826dd9bf07445ab028', '8_线性回归.csv': '8e1273e2b23bfdc007ec1d93a29db6e3033111f31e5b8f462068a7cb5ae026c9'}.items():
    path = Path("CSV模板") / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Demo file changed: {name}")
    templates.append((str(path), "CSV模板"))
# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=templates,
    hiddenimports=['engine','analysis_v02','plot_options','openpyxl', 'xlrd', 'matplotlib.backends.backend_pdf', 'matplotlib.backends.backend_svg'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['plotly', 'PyQt5', 'PyQt6', 'PySide6', 'IPython', 'notebook', 'pyarrow', 'sqlalchemy', 'pytest', 'pydantic'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries, a.datas, [],
    name='StatForge',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
