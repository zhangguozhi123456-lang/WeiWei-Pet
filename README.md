<p align="center">
  <img src="docs/images/mark.png" width="82" alt="薇薇姐的蝴蝶结标志">
</p>
<h1 align="center">薇薇姐桌面宠物</h1>
<p align="center"><strong>WeiWei Desktop Pet</strong>　·　Windows 10 / 11 x64　·　简体中文</p>
<p align="center">你敲键盘，她也陪着打字。偶尔停下来，和她打个招呼吧。</p>
<p align="center">
  <a href="https://zhangguozhi123456-lang.github.io/WeiWei-Pet/#demo"><img src="docs/images/hello.gif" alt="桌宠窗口实录，薇薇姐从待机到抬手挥手，再回到键盘前" width="350"></a>
</p>
<p align="center">
  <a href="https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest/download/WeiWei-Pet-Windows-Setup.exe"><img src="docs/images/download.svg" alt="下载 Windows 安装版" width="169"></a>
  <a href="https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest/download/WeiWei-Pet-Windows-Portable.zip"><img src="docs/images/portable.svg" alt="下载 Windows 绿色版" width="169"></a>
  <a href="https://zhangguozhi123456-lang.github.io/WeiWei-Pet/#demo"><img src="docs/images/demo.svg" alt="在网页里试一试" width="169"></a>
</p>
<p align="center">
  <a href="https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest">最新版本与校验值</a>　·　
  <a href="docs/使用说明.md">使用说明</a>　·　
  <a href="CHANGELOG.md">更新日志</a>　·　
  <a href="MAINTENANCE.md">维护指南</a>
</p>

## 一位坐在键盘前的桌面伙伴

薇薇姐是一款透明、可拖动的 Windows 真人影像桌宠。她会跟随键盘和鼠标动作，也可以在桌面上安静地陪你工作。九种动作使用预先制作的透明动画，下载后可离线运行，无需可灵账号、生成积分或开发环境。

| 敲下几个字 | 试试连点鼠标 |
| :---: | :---: |
| <img src="docs/images/typing.gif" width="284" alt="双手交替敲击白色键盘"> | <img src="docs/images/click.gif" width="284" alt="右手伸向鼠标，握稳后食指连续点击再收手"> |
| 连续输入时接续打字，停下后自然收手。 | 伸手时的点击会排队，握稳后逐次按压。 |

上方挥手动图录自运行中的桌宠窗口。键鼠示例由桌宠播放模块按实际动作帧导出，网页使用同一套素材的轻量版本。

### 可以怎样互动

| 你的操作 | 她的回应 |
| --- | --- |
| 暂停输入 | 自然待机、眨眼，偶尔调整视线 |
| 敲键盘、按回车 | 打字，在“趣味”回车模式下轻拍键盘 |
| 移动鼠标、单击或连点 | 伸手握住鼠标，移动时手腕跟随，点击时食指轻按 |
| 指针轻抚头顶 | 歪头、闭眼、微笑 |
| 右键选择动作 | 挥手、手指比心、双手托腮或趴桌休息 |

还可以从右键菜单打开 **工作计时与倒计时** 和 **今日待办**。桌宠根据本机键鼠活动切换动画，不保存输入文本。偏好和待办在本机保存。网页只响应当前页面的操作，可用按钮在触屏设备体验。

## 安装和第一次使用

准备一台 64 位 Windows 10 或 11 电脑，给程序留出可写空间。两种版本包含相同的主程序和动画，任选一种。

| 版本 | 适合 | 打开方式 |
| --- | --- | --- |
| [Windows 安装版](https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest/download/WeiWei-Pet-Windows-Setup.exe) | 日常使用 | 运行安装向导，从开始菜单打开 |
| [绿色免安装版](https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest/download/WeiWei-Pet-Windows-Portable.zip) | 先试一下或放在自己的文件夹 | 完整解压，双击 `WeiWei-Pet.exe` |

> 两种文件均未使用商业代码签名。请从[正式发行页](https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest)下载。对照同一版本的 [SHA256SUMS.txt](https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest/download/SHA256SUMS.txt) 核对文件。遇到校验不一致或来源不明的文件，请停止运行。

在下载文件夹中打开 PowerShell，按下载类型选择一行。

```powershell
Get-FileHash .\WeiWei-Pet-Windows-Setup.exe -Algorithm SHA256
Get-FileHash .\WeiWei-Pet-Windows-Portable.zip -Algorithm SHA256
```

1. 拖动人物到桌面一角，打开记事本试着打字、点击或移动鼠标。
2. 右键人物或任务栏托盘图标，打开 **偏好设置**。试试调整人物尺寸、绘制质量、置顶、穿透与开机启动。
3. 在 **动作** 中设置播放速度、回车方式、比心概率、启动问好和轻抚头顶。在 **作息** 中设置下班时间、夜间休息、空闲托腮或小睡。
4. 开启鼠标穿透后，可从托盘恢复操作。退出时使用托盘菜单。
5. 打开 **动画工作台**，可逐一预览九种动作。

## 常见问题

**只能在网页上用吗？**  
正式程序在 Windows 本地运行。手机和其他电脑可以[打开网页演示](https://zhangguozhi123456-lang.github.io/WeiWei-Pet/#demo)。网页不控制桌面，计时和待办在 Windows 版中使用。

**为什么单击后要等一下？**  
手在键盘上时，需要先完成伸手动作。伸手期间的点击会保留并依次播放。握稳后轮换三段按压，按实际点击节奏响应，连续快点时可能稍有延迟。调整播放速度不会改变点击节奏。网页演示也会等待当前动作回到合适的衔接位置。

**绿色版打不开或没有人物怎么办？**  
重新完整解压到可写目录，确认 `_internal` 和 `skins` 与主程序同级。不要从压缩包内直接双击，也不要单独移动 EXE。下载时请选择带 Windows 字样的发行文件，GitHub 自动生成的 Source code 压缩包仅含源码。

**如何更新或卸载？**  
先退出并备份应用目录下的 `config`。安装版用新版安装程序升级，卸载可从 Windows 的“已安装的应用”进入。绿色版建议解压到新目录，再迁移配置。卸载时保留用户配置，可自行清理。

## 从源码运行

以下命令面向 64 位 Windows 开发者，需要 Git 和 Python 3.12 x64。首次获取素材要联网，恢复工具只提取清单列出的文件，逐个校验大小和 SHA256。

```powershell
git clone https://github.com/zhangguozhi123456-lang/WeiWei-Pet.git
Set-Location WeiWei-Pet
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/restore_media.py
.\.venv\Scripts\python.exe silk.py --check
.\.venv\Scripts\python.exe silk.py
```

如果已经下载了清单指定版本的绿色包，可在项目根目录改用以下恢复命令。示例假定压缩包在上一级目录。

```powershell
.\.venv\Scripts\python.exe tools/restore_media.py --from-zip ..\WeiWei-Pet-Windows-Portable.zip
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## 项目目录

```text
WeiWei-Pet/
├─ silk.py                  桌宠启动和自检入口
├─ main.py                  上游通用启动辅助逻辑
├─ src/                     窗口、动作衔接、播放、设置、计时和待办
├─ skins/silk/              从对应发行包恢复的本地运行素材
├─ media-manifest.json      固定素材版本、大小和摘要
├─ tools/                   素材恢复与站点检查
├─ scripts/                 预览导出、版本信息与打包
├─ packaging/               PyInstaller 和 NSIS 配置
├─ tests/                   动作、过渡和键鼠回归测试
├─ site/                    GitHub Pages 独立静态网站
├─ docs/                    使用说明、动图与依赖来源
├─ releases/                各版本中文发行说明
├─ LICENSES/                原作与第三方许可
└─ .github/workflows/       网站部署与 Windows 发行草稿
```

## 更新与致谢

**[v1.0.0 · 初次见面](https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/tag/v1.0.0)** 提供九种真人动画、连续输入与点击衔接、偏好设置、工作计时与待办。详见[更新日志](CHANGELOG.md)。

感谢 [zhx-ic 的 GogaPet](https://github.com/zhx-ic/goga-pet)。本项目沿用并修改了原项目的 Windows 窗口、输入检测和部分工具代码，原作的 [MIT 声明](LICENSES/GogaPet-MIT.txt)保留。薇薇姐的播放、素材和展示网站独立维护。

- 程序整体按 [GNU GPL 3.0](LICENSE)（仅此版本）分发。上游和依赖保留各自的许可，详见[组件与源码](docs/SOURCES.md)。
- 人物照片、形象、动画和预览图不在程序的开源授权内。公开下载不代表可以将人物另作他用，请先阅读[版权和使用范围](NOTICE.md)。
