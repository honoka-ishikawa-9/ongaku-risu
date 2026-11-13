# gui
a_kanban = Analysis(
    ['./src/gui/main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz_kanban = PYZ(a_kanban.pure)
exe_kanban = EXE(
    pyz_kanban,
    a_kanban.scripts,
    [],
    exclude_binaries=True,
    name='kanban',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['./assets/icon.png'],
)

# cli
a_cli = Analysis(
    ['./src/cli.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz_cli = PYZ(a_cli.pure)
exe_cli = EXE(
    pyz_cli,
    a_cli.scripts,
    [],
    exclude_binaries=True,
    name='cli',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['./assets/terminal.png'],
)


# health_check
a_health_check = Analysis(
    ['./src/operations/health_check.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz_health_check = PYZ(a_health_check.pure)
exe_health_check = EXE(
    pyz_health_check,
    a_health_check.scripts,
    [],
    exclude_binaries=True,
    name='health_check',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['./assets/terminal.png'],
)


# =========
coll = COLLECT(
    exe_kanban,
    a_kanban.binaries,
    a_kanban.datas,
    exe_cli,
    a_cli.binaries,
    a_cli.datas,
    exe_health_check,
    a_health_check.binaries,
    a_health_check.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ongaku_risu',
)

