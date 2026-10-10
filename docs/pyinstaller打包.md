


[Options](https://pyinstaller.org/en/stable/usage.html#options)
[Using Spec Files](https://pyinstaller.org/en/stable/spec-files.html)
[Create multiple exe's in one folder](https://www.zacoding.com/en/post/pyinstaller-create-multiple-executables/)


## 使用


```sh
conda activate ongaku

set project_dir=E:\my\ongaku-risu

cd /d %project_dir%
set PYTHONPATH=%project_dir%

## 生成 spec 文件
pyi-makespec %project_dir%\src\gui\main.py  --specpath %project_dir%\pyinstaller  --icon %project_dir%\assets\icon.png  --name kanban

pyi-makespec %project_dir%\src\operations\archive_albums.py  --specpath %project_dir%\pyinstaller  --name archive_albums

pyi-makespec %project_dir%\src\operations\export_favourites.py  --specpath %project_dir%\pyinstaller  --name export_favourites

pyi-makespec %project_dir%\src\operations\hardlink_copy.py  --specpath %project_dir%\pyinstaller  --name hardlink_copy

pyi-makespec %project_dir%\src\operations\health_check.py  --specpath %project_dir%\pyinstaller  --name health_check

pyi-makespec %project_dir%\src\operations\merge_albums.py  --specpath %project_dir%\pyinstaller  --name merge_albums

pyi-makespec %project_dir%\src\operations\recode.py  --specpath %project_dir%\pyinstaller  --name recode

pyi-makespec %project_dir%\src\operations\remove_file.py  --specpath %project_dir%\pyinstaller  --name remove_file

pyi-makespec %project_dir%\src\operations\shelve_audios.py  --specpath %project_dir%\pyinstaller  --name shelve_audios

pyi-makespec %project_dir%\src\scrape_metadata\scrape_metadata.py  --specpath %project_dir%\pyinstaller  --name scrape_metadata


pyinstaller %project_dir%\pyinstaller\ongaku_risu.spec  --distpath %project_dir%\pyinstaller\dist  --workpath %project_dir%\pyinstaller\build


# 链接资源
mklink /D %project_dir%\pyinstaller\ongaku_risu\assests  %project_dir%\assets
mklink /D %project_dir%\pyinstaller\ongaku_risu\lang     %project_dir%\lang
mklink /D %project_dir%\pyinstaller\ongaku_risu\tmp      %project_dir%\tmp



```



















