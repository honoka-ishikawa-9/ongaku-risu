<p align="center">
  <img width="160" src="docs/readme_images/ongaku-risu.png" alt="Ongaku-Risu">
</p>

<h1 align="center">Orisu (Ongaku-Risu)</h1>

<p align="center">1 生，跟踪 1,000 个主题，收藏 100,000 张专辑，标记 10,000 首喜爱歌曲。</p>

<p align="center">
  <a href="https://github.com/honoka-ishikawa-9/ongaku-risu/releases/latest">
    <img src="https://img.shields.io/github/v/release/honoka-ishikawa-9/ongaku-risu?color=brightgreen&label=Latest&style=for-the-badge" alt="Latest release">
  </a>
  <img src="https://img.shields.io/badge/Windows-10%2F11-0078D6?style=for-the-badge" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/Python-3.15-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Windows 10 and 11">
</p>


![](docs/readme_images/introduction.png)

## 一、快速开始

1. 下载 `Ongaku-Risu` 。 [Latest Releases](https://github.com/honoka-ishikawa-9/ongaku-risu/releases/latest)

2. 作为样例，下载 `元数据文件目录` 。 [ongaku-metadata.zip](https://github.com/honoka-ishikawa-9/ongaku-risu/releases/download/qucik-start-example/ongaku-metadata.zip)  
解压至，例如， `D:\ongaku-metadata` 。

3. 作为样例，下载 `音频文件目录` 。 [ongaku-resource.zip](https://github.com/honoka-ishikawa-9/ongaku-risu/releases/download/qucik-start-example/ongaku-resource.zip)  
解压至，例如， `D:\ongaku-resource` 。

4. 运行 `kanban.exe` ，配置以上两个目录。


## 二、 `Kanban` 的使用

### 2.1 标记听歌历史

**在 `主题页面`**
1. 点击第一列，选中主题
2. 点击翻页按钮，切换至 `专辑页面`

![](docs/readme_images/step_theme_page.png)

**在 `专辑页面`**
![](docs/readme_images/step_album_page.png)

![](docs/readme_images/lossless.png)  资源状态：无损（`.flac`）  
![](docs/readme_images/lossy.png)     资源状态：有损（`.mp3`）  
![](docs/readme_images/partial.png)   资源状态：不完整  
![](docs/readme_images/missing.png)   资源状态：缺失  
![](docs/readme_images/missing.png) ![](docs/readme_images/metadata_state_0.8.png) ![](docs/readme_images/metadata_state_0.6.png) ![](docs) ![](docs/readme_images/metadata_state_0.4.png) ![](docs/readme_images/metadata_state_0.2.png)  
元数据状态：五种元数据信息是否存在。 (`album`, `catalog number`, `date`, `track title`, `track artist`)

![](docs/readme_images/click_here_to_pin_2.png)

**切换至 `播放页面`**
1. 点击第一列，播放歌曲
2. 右键点击，标记歌曲
![](docs/readme_images/step_play_page.png)

**回到 `播放页面`**  

你可以看到每个主题的收集进度、标记进度。
![](docs/readme_images/theme_mark_progress.png)


### 2.2 上架专辑

**准备步骤**
1. 作为样例，下载两张专辑  
[劇場版 星降る学園のクロニクル ～永遠のプラネタリウム～ 主題歌＆ボーカル集.zip](https://github.com/honoka-ishikawa-9/ongaku-risu/releases/download/qucik-start-example/Hoshifuru-Gakuen-Moive-Theme-Song.zip)  
[Shooting Star Chronicle.zip](https://github.com/honoka-ishikawa-9/ongaku-risu/releases/download/qucik-start-example/Hoshifuru-Gakuen-Shooting-Star-Chronicle.zip)
2. 在`主题界面`，选中主题：`星降る学園のクロニクル [星降学园编年史] [Hoshifuru Gakuen no Chronicle]`
3. 切换至 `专辑界面`

**上架 《Shooting Star Chronicle》**
1. 点击窗口按钮，调整窗口大小。会更方便。
2. 选择专辑 `Shooting Star Chronicle`
3. 选择 3 个音轨。长按 `Ctrl` 键以多选。
4. 资源管理器选中 3 个音频文件，拖入界面中。

![](docs/readme_images/kanban_shelve_album.png)

**上架 《劇場版 星降る学園のクロニクル ～永遠のプラネタリウム～ 主題歌＆ボーカル集》**
1. 选择专辑 `劇場版 星降る学園のクロニクル ～永遠のプラネタリウム～ 主題歌＆ボーカル集`
2. 资源管理器选中专辑文件夹文件，拖入界面中。

![](docs/readme_images/kanban_shelve_album_2.png)

### 2.3 快捷键

![](docs/readme_images/kanban_shortcut.png)

|快捷键|功能|
|:-:|-|
|`Esc`|清空搜索框|
|`F5`|重新扫描文件，刷新界面|
|`` ` ``|专辑界面 调整封面透明度|
|`Tab`|切换界面|
|`Enter`|选中|
|`.`|定位当前的选中|
|`↑` `↓`|上一行/下一行|
|`←` `→`|播放界面，歌曲播放时前进/后退|
|`-`|播放界面，将歌曲标记为听过|
|`+`|播放界面，将歌曲标记为喜欢|


## 三、进阶使用

|程序|功能|
|:-:|-|
|`kanban.exe`|GUI 界面|
|`workbench.exe`|CLI 工作台|
|`update.exe`|更新|
|`hardlink_copy.exe`|额外工具|
|`health_check.exe`|额外工具|
|`recode_text.exe`|额外工具|
|`download_qqmusic.exe`|额外工具|

### 3.1 制作主题元数据文件


|当前支持的元数据网站||
|:-:|:-:|
|[MusicBrainz](https://musicbrainz.org/)|开放内容音乐数据库|
|[VGMdb](https://vgmdb.net/)|电子游戏音乐及动漫原声带的综合性数据库|
|[同人音楽info](https://www.dojin-music.info/)|日本同人音乐|
|[VocaDB](https://vocadb.net/)|Vocaloid|
|[last.fm](https://www.last.fm/)||
|[QQ音乐](https://y.qq.com/)|流媒体音乐平台|
|[网易云音乐](https://music.163.com/)|流媒体音乐平台|
|[amazon music](https://music.amazon.com/)|流媒体音乐平台|
|[Apple Music](https://music.apple.com/cn/new)|流媒体音乐平台|
|[Spotify](https://open.spotify.com/)|流媒体音乐平台|



## 四、开发者

### 4.1 源代码运行

```sh
git clone https://github.com/honoka-ishikawa-9/ongaku-risu.git

cd ongaku-risu

conda create -n ongaku python==3.15
conda activate ongaku

pip install -r requirements.txt

set PYTHONPATH=.

python src\workbench\main.py

```

### 4.2 `pyinstaller` 打包

```sh
conda activate ongaku

# set project dir variable
set project_dir=E:\my\ongaku-risu

cd /d %project_dir%
set PYTHONPATH=%project_dir%
set PYTHONDONTWRITEBYTECODE=1

# pyinstaller
pyinstaller %project_dir%\ongaku_risu.spec --distpath %project_dir%\pyinstaller\dist --workpath %project_dir%\pyinstaller\build

# mklink to use historical data
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\_internal\_assets %project_dir%\assets
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\_internal\_locales   %project_dir%\locales
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\_internal\_bin   %project_dir%\bin
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\caches   %project_dir%\caches
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\database   %project_dir%\database
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\log   %project_dir%\log
mklink /D %project_dir%\pyinstaller\dist\ongaku_risu\tmp   %project_dir%\tmp
mklink %project_dir%\pyinstaller\dist\ongaku_risu\settings.json   %project_dir%\settings.json



```


