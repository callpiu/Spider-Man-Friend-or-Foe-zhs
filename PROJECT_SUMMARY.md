# 《蜘蛛侠：敌友难辨》简体中文增强项目总结

## 1. 项目目标

本项目面向《Spider-Man: Friend or Foe》PC 英文版，目标是把原有的中文文本汉化扩展成更完整的中文体验。

最终内容包括：

- 中文界面、菜单文本和中文字体
- 实时演算过场、战斗对白、队友接话、教学语音和天空母舰广播字幕
- 蜘蛛侠的战斗吐槽、重复台词和唱歌台词字幕
- 高清播片过场的内嵌中文字幕
- 现代分辨率、显示模式和抗锯齿设置
- 低负载兼容模式和原生 DirectX 9 启动选项
- 可复现的汉化整合包构建流程

公开补丁适用于 PC 英文版 1.0.0.118。旧版中文补丁使用 1.0.0.111，两者不能混装。

## 2. 项目来源与分工

原版中文文本和字体来自「網遊从者」发布的汉化作品。

[原版文本汉化发布页](https://www.bilibili.com/video/BV173xs6AEqp)

「非鱼er」发布了完整剧情汉化视频。本项目在原有文本汉化基础上，继续为实时演算剧情和游戏语音制作字幕。

[完整剧情汉化发布页](https://www.bilibili.com/video/BV1wgUTz8Eg7)

高清播片画面和章节回顾参考 OsitoGames 的 Nexus Mods 项目。

[Enhanced Cutscenes and Story Recaps](https://www.nexusmods.com/spidermanfriendorfoe/mods/5)

本项目负责版本适配、字体补丁、实时语音字幕、翻译审校、过场字幕、Bink 编码、画面设置工具和发布整合。

## 3. 发布内容

### GitHub 仓库

[Spider-Man-Friend-or-Foe-zhs](https://github.com/callpiu/Spider-Man-Friend-or-Foe-zhs)

仓库提供补丁源码、字幕参考数据、中文资源、七段 ASS 字幕、过场制作脚本和构建说明。

### 汉化整合包

[下载 v1.0.7 汉化整合包](https://github.com/callpiu/Spider-Man-Friend-or-Foe-zhs/releases/download/v1.0.7/SpiderMan_FoF_118_Chinese_Bundle_v1.0.7.zip)

整合包包含文本汉化、中文字体、实时外挂字幕、2,490 条语音参考特征、145 条恢复和补充台词数据、汉化安装与恢复功能、画面设置工具、Windows x64 Python、NumPy、PyAudioWPatch 和 dgVoodoo2 x86 D3D9 组件。

整合包不包含游戏本体、Game.exe、游戏存档、原始游戏音频或过场动画 BIK 文件。

### 高清中文字幕过场包

[百度网盘下载](https://pan.baidu.com/s/1n4F-r-iA_Ckc8I526QGrSw?pwd=6666)

提取码为 6666。过场包包含 intro、mb_plot 和 mb_loc1 至 mb_loc5 共七段带内嵌中文字幕的 BIK 文件。

## 4. 汉化与字幕系统

### 文本汉化

安装器会校验并替换 Game.exe、art/fe/english.loc、art/fe/fonts/arial60.res 和 art/fe/fonts/foldmedium18.res。

安装器会把英文原文件保存到游戏目录下的 FoF-118-originals，恢复英文时使用这份备份。文件版本不符合 1.0.0.118 校验值时，安装器会停止操作，避免覆盖未知版本文件。

### 实时语音字幕

实时字幕程序使用 Windows 默认播放设备的 WASAPI 回环音频，每约 120 毫秒读取一次声音，转换为 16 kHz 单声道后提取频带特征，再与预先提取的游戏语音参考库进行匹配。

匹配器结合连续命中、相似度、候选差距和特殊台词规则决定是否显示字幕。蜘蛛侠单独发言和队友接话的重复台词使用共用台词时间表处理，队友接话仍保留各自录音匹配。

播片程序检测到 intro.bik、mb_plot.bik 或 mb_loc1.bik 至 mb_loc5.bik 正在播放时，会暂停外挂字幕，避免内嵌字幕与外挂字幕重复显示。

### 播片字幕

七段高清播片共制作 298 条 ASS 字幕。字幕采用微软雅黑、白字黑边、底部居中样式，直接烧录进 BIK 视频。

高清素材中的 mb_plot.bik 原本使用意大利语音轨。处理时保留高清画面，从英文原版同名 BIK 文件取第一条音轨。其他六段使用各自高清文件的原有音轨。

## 5. 高清过场制作流程

1. 用 FFmpeg 提取 16 kHz 单声道音频。
2. 使用 faster-whisper medium 生成英语初稿和词级时间戳。
3. 对照原音修正连读、吞音、漏句和角色名。
4. 参考游戏原文和审校意见统一中文翻译。
5. 调整字幕入点、出点、断句和行宽。
6. 使用 FFmpeg 的 ASS 滤镜生成带字幕的临时 MP4。
7. 使用 RAD Video Tools 编码为游戏使用的 Bink 1。
8. 检查 Bink 文件头、帧数、分辨率、帧率、音轨、完整解码和游戏自带 binkw32.dll 逐帧解码。

字幕渲染使用 H.264、CRF 19、yuv420p 和 AAC 192 kbps。Bink 兼容编码使用 /Bink1Old、/DataRate2040000、/KeyRate650000、/SoundCompress4 和 /CPUs6。成品保持 1280×704、60 fps 和游戏需要的音频元数据。

早期高码率版本曾导致游戏开场读取缓冲区过大并闪退。最终兼容编码经过游戏解码和播放验证。

## 6. 画面设置

整合包提供三个渲染模式。

| 模式 | 默认设置 | 用途 |
| --- | --- | --- |
| 兼容模式（低负载） | 1280×720 窗口，关闭强制抗锯齿 | 黑屏、战斗掉帧或输入延迟时优先测试 |
| 高清增强（DX11） | 1920×1080 无边框窗口全屏 | 支持 2K、4K 和可选 8 倍 MSAA |
| 原生 DirectX 9 | 1024×768，使用游戏自身设置 | 绕过 dgVoodoo2 排查黑屏 |

外挂字幕需要窗口模式或无边框窗口全屏。原生 DirectX 9 模式停用自动启动外挂字幕，内嵌在播片里的字幕仍然有效。

设置工具只会移除自己安装且校验正确的 D3D9.dll 和 dgVoodoo.conf。遇到其他版本的图形组件时，工具会保留文件并提示用户。

## 7. 构建整合包

需要 Windows x64、Git、完整的 CPython 3.12 x64、Tcl/Tk 8.6、pip 和网络连接。

项目锁定以下依赖：

- NumPy 2.3.5
- PyAudioWPatch 0.2.12.9

在 PowerShell 中执行：

~~~powershell
git clone https://github.com/callpiu/Spider-Man-Friend-or-Foe-zhs.git
Set-Location Spider-Man-Friend-or-Foe-zhs
py -3.12 -B -X utf8 build.py
Get-FileHash .\dist\SpiderMan_FoF_118_Chinese_Bundle_v1.0.7.zip -Algorithm SHA256
~~~

build.py 会校验汉化资源、复制 Python 和 Tcl/Tk 运行库、下载并校验依赖、检查字幕索引、执行 ZIP CRC 检查，并确认包内没有游戏本体、存档、BIK、MP4、XWB、WAV 或本地项目路径。

## 8. 构建过场字幕

需要 FFmpeg、RAD Video Tools、高清过场 BIK、英文原版 mb_plot.bik、字幕 ASS 文件和微软雅黑字体。

~~~powershell
py -3.12 tools\build_movies.py --hd D:\Sources\Movies-5-1-1781021134.zip --english D:\Sources\English\mb_plot.bik --check-only
py -3.12 tools\build_movies.py --hd D:\Sources\Movies-5-1-1781021134.zip --english D:\Sources\English\mb_plot.bik --ffmpeg C:\Tools\ffmpeg\bin\ffmpeg.exe --rad C:\Tools\RADVideo\radvideo64.exe
~~~

脚本默认输出到 build\movies，可以用 --only intro 单独制作一段，也可以用 --out 指定其他输出目录。脚本会检查高清源文件头、编码后的帧数和音轨信息，并用 FFmpeg 完整解码成片。

## 9. 测试结果

已完成以下验证：

- 公开 ZIP CRC 校验
- 从干净仓库副本重新构建
- 便携式 Python、Tkinter、NumPy 和 PyAudioWPatch 导入测试
- 字幕参考库载入测试
- 文本汉化安装、重复安装和恢复英文测试
- 原始文件哈希恢复测试
- 兼容模式、高清增强和原生 DirectX 9 启动测试
- 配置写入失败时的回滚测试
- 外部 D3D9.dll 保护测试
- 七段 BIK 的帧数、音轨和解码测试
- 游戏存档和注册表恢复测试

实时字幕运行库包含 2,490 条语音参考。蜘蛛侠重复台词专项审计覆盖 425 个录音和 49 组短语，检查了单独发言、队友接话和混合音频条件。

## 10. 已知限制

- 游戏本体和原始游戏资源需要玩家自行准备。
- 实时字幕依赖系统回环音频。背景音乐、战斗音效、多人同时说话和音频设备切换可能造成漏显或误判。
- 实时字幕需要英语配音。
- 修改播片译文后需要重新渲染并编码 BIK。
- BIK 重编码会产生有损压缩。
- 原生 DX9 模式主要用于排查 dgVoodoo2 引起的黑屏，外挂字幕不会自动启动。
- 不同显卡、驱动、显示器和 Windows 配置可能影响窗口模式、输入延迟和黑屏表现。
- 项目没有修改游戏 AI 逻辑。
- 过场动画包遵循原作者页面列出的使用和分发条件。

## 11. 当前版本

- 汉化整合包：v1.0.7
- 适用游戏：PC 英文版 1.0.0.118
- 实时语音参考：2,490 条
- 过场字幕：7 段，298 条
- Git 提交：2c789ec
- Windows x64 运行库：CPython 3.12.10
- NumPy：2.3.5
- PyAudioWPatch：0.2.12.9

## 12. 署名与许可

- 非鱼er · [完整剧情汉化发布视频](https://www.bilibili.com/video/BV1wgUTz8Eg7)
- 網遊从者 · [原版文本汉化与字体来源](https://www.bilibili.com/video/BV173xs6AEqp)
- OsitoGames · [高清过场与章节回顾参考](https://www.nexusmods.com/spidermanfriendorfoe/mods/5)
- Dege · [dgVoodoo2 文档与分发条款](https://dege.fw.hu/dgVoodoo2/ReadmeGeneral_page/)

本项目原创代码使用 [MIT 许可证](LICENSE)。原游戏、原汉化资源、字体、过场素材和第三方组件的权利归各自权利人所有，并分别遵循对应的许可和使用条件。

