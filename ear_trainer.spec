# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from pathlib import Path

# Get the project root directory
project_root = Path(os.path.dirname(os.path.abspath(SPEC)))

# Find Textual package location to include CSS files
textual_path = None
for path in sys.path:
    candidate = Path(path) / 'textual'
    if candidate.exists() and candidate.is_dir():
        textual_path = str(candidate)
        break

# Collect data files
datas = []

# Include Textual CSS files
if textual_path:
    datas.append((textual_path, 'textual'))

# Include ear_trainer app styles
app_styles = project_root / 'ear_trainer' / 'app' / 'styles'
if app_styles.exists():
    datas.append((str(app_styles), 'ear_trainer/app/styles'))

# Collect all hidden imports
hiddenimports = [
    # Textual dependencies
    'textual',
    'textual.app',
    'textual.widgets',
    'textual.containers',
    'textual.screen',
    'textual.events',
    'textual.work',
    
    # Audio dependencies
    'sounddevice',
    'numpy',
    'numpy.core',
    'numpy.core._multiarray_umath',
    
    # ear_trainer modules
    'ear_trainer',
    'ear_trainer.__main__',
    'ear_trainer.main',
    'ear_trainer.audio',
    'ear_trainer.music_theory',
    'ear_trainer.engine',
    'ear_trainer.engine.base',
    'ear_trainer.engine.note',
    'ear_trainer.engine.interval',
    'ear_trainer.engine.chord',
    'ear_trainer.engine.scale',
    'ear_trainer.engine.melody',
    'ear_trainer.engine.cadence',
    'ear_trainer.app',
    'ear_trainer.app.app',
    'ear_trainer.app.screens',
    'ear_trainer.app.screens.main_menu',
    'ear_trainer.app.screens.training',
    'ear_trainer.app.screens.summary',
    'ear_trainer.app.screens.config',
    'ear_trainer.app.widgets',
    'ear_trainer.app.widgets.replay_bar',
    'ear_trainer.app.widgets.score_bar',
]

a = Analysis(
    ['ear_trainer/__main__.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'scipy',
        'pandas',
        'IPython',
        'jupyter',
        'notebook',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='ear-trainer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Keep console for Textual TUI
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
