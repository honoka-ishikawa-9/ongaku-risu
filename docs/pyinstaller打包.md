


[Options](https://pyinstaller.org/en/stable/usage.html#options)
[Using Spec Files](https://pyinstaller.org/en/stable/spec-files.html)
[Create multiple exe's in one folder](https://www.zacoding.com/en/post/pyinstaller-create-multiple-executables/)


## 使用


```sh
conda activate ongaku

set project_dir=E:\my\ongaku-risu

cd /d %project_dir%
set PYTHONPATH=%project_dir%
set PYTHONDONTWRITEBYTECODE=1

## 生成 spec 文件
pyi-makespec --specpath %project_dir%\pyinstaller %project_dir%\src\gui\main.py --icon %project_dir%\assets\icon.png --name kanban

pyi-makespec --specpath %project_dir%\pyinstaller %project_dir%\src\operations\health_check.py --name health_check

pyi-makespec --specpath %project_dir%\pyinstaller %project_dir%\src\cli.py --name cli


# 合并 spec 文件 -> ongaku_risu.spec

# pyinstaller
pyinstaller %project_dir%\ongaku_risu.spec --distpath %project_dir%\pyinstaller\dist --workpath %project_dir%\pyinstaller\build


# 链接资源
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\_internal\_assets %project_dir%\assets
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\_internal\_locales   %project_dir%\locales
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\_internal\_bin   %project_dir%\bin
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\caches   %project_dir%\caches
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\database   %project_dir%\database
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\log   %project_dir%\log
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\tmp   %project_dir%\tmp
mklink %project_dir%\pyinstaller\dist\ongaku_risu\settings.json   %project_dir%\settings.json



```


## 精简项目

```log
_internal\PySide6
    Qt6Quick.dll    - Qt 的 QML/Quick 渲染引擎
    Qt6Qml.dll      - Qt 的 QML/Quick 渲染引擎
    Qt6Pdf.dll      - Qt PDF 模块
    opengl32sw.dll  - OpenGL 支持与软件光栅化兜底（opengl32sw.dll 常见于无独立显卡或驱动不支持硬件 OpenGL 的机器）。
    avcodec-63.dll  - FFmpeg 的音视频编解码与封装格式库（对应 av 包）。
    avformat-63.dll - FFmpeg 的音视频编解码与封装格式库（对应 av 包）。
    Qt6OpenGL.dll   - OpenGL 支持与软件光栅化兜底（opengl32sw.dll 常见于无独立显卡或驱动不支持硬件 OpenGL 的机器）。
    translations    - Qt 自带的多语言翻译文件（如 qtbase_*.qm）。


```
















