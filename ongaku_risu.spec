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

# baker
a_baker = Analysis(
    ['./src/baker.py'],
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
pyz_baker = PYZ(a_baker.pure)
exe_baker = EXE(
    pyz_baker,
    a_baker.scripts,
    [],
    exclude_binaries=True,
    name='baker',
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
    icon=['./assets/breadmaker.png'],
)


# hardlink_copy
a_hardlink_copy = Analysis(
    ['./src/operations/hardlink_copy.py'],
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
    ['./src/operations/recode_text.py'],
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


# download_music
a_download_music = Analysis(
    ['./src/operations/download_music/download_music.py'],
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
pyz_download_music = PYZ(a_download_music.pure)
exe_download_music = EXE(
    pyz_download_music,
    a_download_music.scripts,
    [],
    exclude_binaries=True,
    name='download_music',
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

    exe_baker,
    a_baker.binaries,
    a_baker.datas,

    exe_hardlink_copy,
    a_hardlink_copy.binaries,
    a_hardlink_copy.datas,

    exe_recode_text,
    a_recode_text.binaries,
    a_recode_text.datas,

    exe_download_music,
    a_download_music.binaries,
    a_download_music.datas,

    exe_health_check,
    a_health_check.binaries,
    a_health_check.datas,

    strip=False,
    upx=True,
    upx_exclude=[],
    name='ongaku_risu',
)

