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

# workbench
a_workbench = Analysis(
    ['./src/workbench/main.py'],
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
pyz_workbench = PYZ(a_workbench.pure)
exe_workbench = EXE(
    pyz_workbench,
    a_workbench.scripts,
    [],
    exclude_binaries=True,
    name='workbench',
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
    icon=['./assets/workbench.png'],
)

# health_check
a_health_check = Analysis(
    ['./src/workbench/health_check.py'],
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

# hardlink_copy
a_hardlink_copy = Analysis(
    ['./src/standalones/hardlink_copy.py'],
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
pyz_hardlink_copy = PYZ(a_hardlink_copy.pure)
exe_hardlink_copy = EXE(
    pyz_hardlink_copy,
    a_hardlink_copy.scripts,
    [],
    exclude_binaries=True,
    name='hardlink_copy',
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


# recode_text
a_recode_text = Analysis(
    ['./src/standalones/recode_text.py'],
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
pyz_recode_text = PYZ(a_recode_text.pure)
exe_recode_text = EXE(
    pyz_recode_text,
    a_recode_text.scripts,
    [],
    exclude_binaries=True,
    name='recode_text',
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


# update
a_update = Analysis(
    ['./src/update.py'],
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
pyz_update = PYZ(a_update.pure)
exe_update = EXE(
    pyz_update,
    a_update.scripts,
    [],
    exclude_binaries=True,
    name='update',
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
    icon=['./assets/update.png'],
)


# download_qqmusic
a_download_qqmusic = Analysis(
    ['./src/standalones/download_qqmusic/download_qqmusic.py'],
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
pyz_download_qqmusic = PYZ(a_download_qqmusic.pure)
exe_download_qqmusic = EXE(
    pyz_download_qqmusic,
    a_download_qqmusic.scripts,
    [],
    exclude_binaries=True,
    name='download_qqmusic',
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

    exe_workbench,
    a_workbench.binaries,
    a_workbench.datas,

    exe_hardlink_copy,
    a_hardlink_copy.binaries,
    a_hardlink_copy.datas,

    exe_recode_text,
    a_recode_text.binaries,
    a_recode_text.datas,

    exe_download_qqmusic,
    a_download_qqmusic.binaries,
    a_download_qqmusic.datas,

    exe_health_check,
    a_health_check.binaries,
    a_health_check.datas,

    exe_update,
    a_update.binaries,
    a_update.datas,

    strip=False,
    upx=True,
    upx_exclude=[],
    name='ongaku_risu',
)

