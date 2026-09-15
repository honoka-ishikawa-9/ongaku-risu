


[Options](https://pyinstaller.org/en/stable/usage.html#options)
[Using Spec Files](https://pyinstaller.org/en/stable/spec-files.html)
[Create multiple exe's in one folder](https://www.zacoding.com/en/post/pyinstaller-create-multiple-executables/)

## 使用


```sh
conda activate ongaku

cd /d E:\my\ongaku-project

set PYTHONPATH=.


pyi-makespec src\operations\health_check.py ^
--specpath .\pyinstaller ^
--name health_check

pyi-makespec src\cli\main.py ^
--specpath .\pyinstaller ^
--icon assets\cli.png ^
--name cli

pyi-makespec src\gui\main.py ^
--specpath .\pyinstaller ^
--noconsole ^
--icon assets\icon.png ^
--name kanban

## 合并 spec 文件 -> ongakuproject.spec

pyinstaller .\pyinstaller\ongakuproject.spec ^
--distpath .\pyinstaller\dist ^
--workpath .\pyinstaller\build


# 链接资源
mklink /D .\pyinstaller\dist\ongakuproject\assests E:\my\ongaku-project\assets
mklink /D .\pyinstaller\dist\ongakuproject\lang E:\my\ongaku-project\lang
mklink /D .\pyinstaller\dist\ongakuproject\bin E:\my\ongaku-project\bin
mklink /D .\pyinstaller\dist\ongakuproject\tmp E:\my\ongaku-project\tmp
mklink .\pyinstaller\dist\ongakuproject\settings.toml E:\my\ongaku-project\settings.toml



```



















