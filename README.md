# 蜘蛛侠：敌友难辨｜PC 简体中文补丁

完整项目总结请参阅 [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)。

**[下载汉化整合包 v1.0.7](https://github.com/callpiu/Spider-Man-Friend-or-Foe-zhs/releases/download/v1.0.7/SpiderMan_FoF_118_Chinese_Bundle_v1.0.7.zip)** · [高清中文字幕过场动画（百度网盘，提取码 6666）](https://pan.baidu.com/s/1n4F-r-iA_Ckc8I526QGrSw?pwd=6666) · [B 站发布视频 · 非鱼er](https://www.bilibili.com/video/BV1wgUTz8Eg7)

在 [網遊从者的原版文本汉化](https://www.bilibili.com/video/BV173xs6AEqp) 基础上，本项目将中文界面和字体适配到了 PC 英文版 **1.0.0.118**，并为实时演算剧情、战斗对白、队友接话、教学语音和天空母舰广播加入中文字幕。蜘蛛侠在战斗中的吐槽和唱歌台词也有对应字幕。

| 下载内容 | 用途 |
| --- | --- |
| [汉化整合包](https://github.com/callpiu/Spider-Man-Friend-or-Foe-zhs/releases/tag/v1.0.7) | 文本汉化、实时外挂字幕、画面设置工具和 Windows x64 运行库 |
| [高清过场动画包](https://pan.baidu.com/s/1n4F-r-iA_Ckc8I526QGrSw?pwd=6666) | 单独下载的 7 段内嵌简体中文字幕的 `.bik` 播片，提取码 `6666` |

请自备英文游戏本体。GitHub 提供汉化补丁、工具源码和字幕稿，播片视频通过上面的网盘单独下载。

## 安装与启动

适用环境为 Windows 10 / 11 64 位和通过校验的 **Game.exe 1.0.0.118**。右键 `Game.exe` →「属性」→「详细信息」可查看版本。旧汉化版使用 **1.0.0.111**，请先准备对应的 1.0.0.118 英文版，避免混装。

1. 在 [Releases](https://github.com/callpiu/Spider-Man-Friend-or-Foe-zhs/releases) 中下载文件名以 `SpiderMan_FoF_118_Chinese_Bundle` 开头的 ZIP。将它完整解压到可写目录。GitHub 自动生成的 `Source code` 压缩包供开发者构建使用。
2. 退出游戏，双击 **打开中文与画面设置.cmd**，选择游戏目录里的 `Game.exe`，点击「安装汉化」。
3. 如需高清字幕播片，先备份游戏目录下的 `art\fe\movies`，将网盘包中的 7 个 BIK 文件复制到这里，覆盖同名文件。确认路径为 `art\fe\movies\intro.bik`，保留目录中的其他播片。
4. 需要实时字幕时，选择「兼容模式」或「高清增强」，使用窗口或无边框窗口全屏，勾选「启动游戏时同时启动外挂中文字幕」，点击「保存并启动」。也可以单独运行 **仅启动外挂字幕.cmd**。

### 画面设置

| 模式 | 默认设置 | 适用情况 |
| --- | --- | --- |
| 兼容模式（低负载） | 1280×720 窗口，关闭强制抗锯齿 | 初次运行、战斗掉帧或输入延迟。可改为无边框窗口全屏 |
| 高清增强（DX11） | 1920×1080 无边框窗口全屏 | 支持 2K（2560×1440）、4K（3840×2160）及可选 8 倍 MSAA |
| 原生 DirectX 9 | 1024×768，使用游戏自身的显示设置 | 绕过 dgVoodoo2 排查黑屏。此模式停用自动启动外挂字幕，内嵌字幕仍可显示 |

从 v1.0.6 升级时会沿用已有的高清设置。要降低负载，请手动选择兼容模式。遇到黑屏可再试原生 DX9。如果仅在开始新游戏时黑屏，可以换回备份的原版播片做对照。

### 字幕与恢复

- **实时对白**使用 Windows 默认播放设备的回环音频，在本机与 2,490 条预先提取的语音特征匹配。请使用英语配音并保持游戏在前台。切换耳机或扬声器后需重启字幕程序。密集音效、背景音乐和多人同时说话可能导致漏显或误判。
- **播片字幕**直接压入视频。程序检测到 `intro.bik`、`mb_plot.bik` 或 `mb_loc1.bik` 至 `mb_loc5.bik` 正在播放时，会暂停外挂字幕以避免重复。检测依据是文件名，使用原版同名播片时也会暂停。
- **恢复**时请先退出游戏。点「恢复原设置」还原画面配置，点「恢复英文」还原文本和字体。请保留游戏目录下的 `FoF-118-originals` 和 `FoF-graphics-backup.json`。播片需用自己备份的 `movies` 恢复。

## 从源码构建汉化整合包

使用 Windows x64、Git 和完整的 [CPython 3.12 x64](https://www.python.org/downloads/release/python-31210/)（含 pip、Tcl/Tk）。建议使用干净的 Python 安装，构建脚本会从其基础目录复制运行库和标准库。发布版使用 Python 3.12.10。

在 PowerShell 中执行以下命令。首次构建需要联网下载两个锁定版本的 Windows x64 wheel。

```powershell
git clone https://github.com/callpiu/Spider-Man-Friend-or-Foe-zhs.git
Set-Location Spider-Man-Friend-or-Foe-zhs
py -3.12 -B -X utf8 build.py
Get-FileHash .\dist\SpiderMan_FoF_118_Chinese_Bundle_v1.0.7.zip -Algorithm SHA256
```

成功后会生成 `dist\SpiderMan_FoF_118_Chinese_Bundle_v1.0.7.zip`。构建过程如下。

1. [build.py](build.py) 从 [app](app/) 读取便携版程序、字幕数据和汉化资源，从 [bundle](bundle/) 读取启动脚本与说明。根据 [manifest.json](app/localization/manifest.json) 校验汉化文本及两份字体。
2. 复制 CPython、Tcl/Tk 和标准库，按 [requirements.txt](requirements.txt) 下载并校验 NumPy 2.3.5 和 PyAudioWPatch 0.2.12.9。缓存位于 `build\wheels`。字幕程序使用 64 位运行库，32 位游戏使用 [dgVoodoo2](app/dgVoodoo2/) 的 x86 D3D9 组件。
3. 用打包后的解释器检查模块、Tcl、D3D9 组件哈希及字幕索引，压缩后执行 ZIP CRC 和文件清单检查。脚本最后打印本次构建的 SHA-256。系统运行库及 ZIP 时间戳可能使各次构建的哈希不同。

仓库已提供构建输入，构建整合包无需安装游戏或下载视频。安装时，[安装器](app/portable_localization.py) 才会检查玩家本机的游戏文件、备份英文资源，并根据 [字体补丁差异表](app/localization/exe-edits.json) 修改 `Game.exe` 对应的 23 个字节。原版游戏可执行文件由玩家本机提供。

### 实时字幕如何工作

[字幕程序](app/live_subtitles.py) 每隔约 120 毫秒读取一次播放音频，转为 16 kHz 单声道。[匹配器](app/matcher.py) 将频带特征与 `app/references.npz` 比较，结合连续命中、相似度和候选差距判断台词。字幕文本和起止时间保存在 [cues.json](app/cues.json) 中。

蜘蛛侠单独说话和队友接话的录音可能包含同一句开场白。[共用台词时间表](app/spider_dialogue_groups.json) 将这些片段归为同一句，队友接话仍按各自录音匹配。修改现有译文可编辑 `cues.json` 后重新构建。新增录音需要另行提取语音特征并同步更新索引。

## 给高清过场动画添加中文字幕

高清画面和章节回顾参考 OsitoGames 的 [Enhanced Cutscenes and Story Recaps（Nexus Mods #5）](https://www.nexusmods.com/spidermanfriendorfoe/mods/5)。本项目按这套高清素材的时间轴制作了 [7 份 ASS 字幕](subtitles/)，共 298 条。请自行准备可使用的源素材，并遵守原作者页面列出的修改和分发条件。

### 制作流程

1. **听校和翻译**。用 FFmpeg 提取 16 kHz 单声道语音，由 faster-whisper medium 生成英语初稿和词级时间戳。结合原声修正漏句、角色称呼与口语，再调整中文断句和入出点。成稿使用微软雅黑、底部居中、白字黑边。
2. **替换一段配音**。高清素材中的 `mb_plot.bik` 为意大利语。保留高清画面，从英文原版同名文件取第一条音轨。FFmpeg 用 `-map 0:v:0 -map 1:a:0` 组合，其他六段使用各自原有音轨。
3. **烧录字幕**。用 FFmpeg 的 `ass` 滤镜渲染字幕，生成临时 MP4，视频使用 libx264、CRF 19、yuv420p，音频使用 AAC 192 kbps。
4. **编码与校验**。用 RAD Video Tools 转为旧版 Bink 1（`BIKi`），按源文件限制帧数。编码参数为 `/Bink1Old /DataRate2040000 /KeyRate650000 /SoundCompress4`。成品保持 1280×704、60 fps 和一条立体声音轨。重编码有损。早期高码率版本在游戏开场触发过缓冲区问题，因此还需在游戏中验证播放。

### 用现成字幕重新制作

准备 [FFmpeg](https://ffmpeg.org/download.html)（含 libass、libx264）、[RAD Video Tools](https://www.radgametools.com/bnkdown.htm) 及微软雅黑字体。以下命令中的路径为示例。`--hd` 可传入含 `movies/*.bik` 的高清 ZIP，或直接包含七个 BIK 的目录。`--english` 指向替换前备份的英语原版 `mb_plot.bik`。

```powershell
$hd = 'D:\Sources\Movies-5-1-1781021134.zip'
$english = 'D:\Sources\English\mb_plot.bik'
$ffmpeg = 'C:\Tools\ffmpeg\bin\ffmpeg.exe'
$rad = 'C:\Tools\RADVideo\radvideo64.exe'

py -3.12 tools\build_movies.py --hd $hd --english $english --check-only
py -3.12 tools\build_movies.py --hd $hd --english $english --ffmpeg $ffmpeg --rad $rad
```

[制作脚本](tools/build_movies.py) 默认输出到 `build\movies`，可加 `--only intro` 单独制作开场，或用 `--out` 选择新的输出目录。脚本会检查高清源文件头、编码后的帧数和音轨信息，并用 FFmpeg 完整解码成片。确认播放正常后再复制到游戏目录。视频构建独立于汉化整合包。

## 署名与许可

- **非鱼er** · [《蜘蛛侠：敌友难辨》完整剧情汉化发布视频](https://www.bilibili.com/video/BV1wgUTz8Eg7)
- **網遊从者** · [原版文本汉化与字体来源](https://www.bilibili.com/video/BV173xs6AEqp)
- **OsitoGames** · [高清过场与章节回顾参考](https://www.nexusmods.com/spidermanfriendorfoe/mods/5)
- **Dege** · [dgVoodoo2 文档与分发条款](https://dege.fw.hu/dgVoodoo2/ReadmeGeneral_page/)，本项目使用 2.82.5 的 x86 D3D9 组件。

本项目原创代码采用 [MIT 许可证](LICENSE)。原游戏、原汉化资源、字体及第三方组件的权利归各自权利人所有，分别遵循其许可和使用条件。
