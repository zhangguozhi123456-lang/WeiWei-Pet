# 薇薇姐桌面宠物 · 维护手册

第一次维护可以先改一处说明，熟悉提交的过程。更新桌面程序时，再按本页的版本流程操作。

## 先认识三个位置

- **Code** 保存主分支源码、网页和预览动图。Windows 用户要下载的两个大文件留在 Releases。
- **Actions** 显示网站部署和 Windows 自动打包的执行过程。点开失败的任务，查看最先报错的一步。
- **Releases** 存放正式版本和草稿。[最新正式版](https://github.com/zhangguozhi123456-lang/WeiWei-Pet/releases/latest)直接决定网站的下载目标。

## 只改文字或网站

在自己的 [WeiWei-Pet 仓库](https://github.com/zhangguozhi123456-lang/WeiWei-Pet) 打开文件，点击铅笔图标。修改后先点 Preview，核对无误再点 Commit changes 并写清变更。若通过分支提交，需要合并到 main。

- 修改 README 后，仓库首页随提交更新。
- 修改 `site/` 后，Actions 中的“部署展示网站”会将这个目录部署到 [GitHub Pages](https://zhangguozhi123456-lang.github.io/WeiWei-Pet/)。设置在 Settings → Pages → Build and deployment → Source，选择 GitHub Actions。
- 站点不使用第三方脚本、统计服务或私有密钥。域名使用 GitHub 的免费项目地址。自定义域名、付费签名和付费运行器都不需要。

## 发布 v1.0.1

以下示例假定 v1.0.0 已经公开，且这次继续沿用原素材。从已登录的个人账号操作，先在项目目录确认 `git remote -v` 只指向自己的仓库。不要在原始 GogaPet 目录操作。

1. 在工作副本修改代码，把 `VERSION` 和 `main.py` 的 `APP_VERSION` 同时改成 `1.0.1`。更新 `CHANGELOG.md`，新建 `releases/v1.0.1.md`，写清实际修改和已知问题。
2. 按 [README](README.md) 恢复开发环境和运行素材。执行下方检查，运行桌宠，逐一试打字、回车、连点、纯移动、挥手，以及重启后恢复设置。
3. 用 `git status` 和 `git diff` 检查变更。只将所需文件加入提交。仔细检查页面照片、素材权限和第三方版权，勿上传未授权人物、账号、待办、日志、原始视频和私人路径。
4. 将测试通过的修改提交到自己的 main，再推送同名版本标签。若该标签已经用过，改用新版本号，避免覆盖旧版。
5. 打开 Actions → Windows 打包与发行草稿。成功后在 Releases 中打开 Draft，下载草稿里的两个包与 SHA256SUMS.txt，检查校验值，并在干净的 Windows 账户或测试机上试用。若工作流失败，修复后再发新标签，先查明是否已经有同名草稿。
6. 核对说明、文件名、可用性和素材许可。确认设为最新正式版后，点击 Publish release。再把网站和 README 的版本文字与变更记录更新到新版本，核对网站两种下载按钮。下载目标始终通过 `/releases/latest/download/` 获取，不需要修改文件地址。

### 在项目根目录做检查

```powershell
.\.venv\Scripts\python.exe tools/restore_media.py
.\.venv\Scripts\python.exe tools/check_site.py
.\.venv\Scripts\python.exe silk.py --check
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe silk.py
git status
git diff
```

示例只提交版本号和说明。若还修改了程序，另行列出这些文件并检查暂存内容。在确认目标仓库及发布范围后再执行推送。

```powershell
git remote -v
git add VERSION main.py CHANGELOG.md releases/v1.0.1.md
git diff --cached
git commit -m "准备 v1.0.1"
git push origin main
git tag -a v1.0.1 -m "薇薇姐桌面宠物 v1.0.1"
git push origin v1.0.1
```

## 在本地打包

需要 Windows x64、Python 3.12 x64、项目依赖和 [NSIS 3.11](https://sourceforge.net/projects/nsis/files/NSIS%203/3.11/)。将 NSIS 解压到项目根目录的 `.tools/nsis-3.11`。构建会更新 dist 下的构建目录，先把实际使用的程序和配置移到其他位置。

```powershell
$env:WEIWEI_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:MAKENSIS = (Resolve-Path .\.tools\nsis-3.11\makensis.exe).Path
.\packaging\build.ps1
Get-Content .\dist\SHA256SUMS.txt
```

输出为 `WeiWei-Pet-Windows-Setup.exe`、`WeiWei-Pet-Windows-Portable.zip` 和 `SHA256SUMS.txt`。源码树和发行包的依赖说明见 [docs/SOURCES.md](docs/SOURCES.md)。不要从桌宠的日常运行目录打包，以免混入个人设置。

## 素材和故障恢复

- `media-manifest.json` 的 version 是**素材来源版本**。旧版素材不变时保持 `v1.0.0`，保留对应绿色包。仓库不直接跟踪 `skins/`。
- 换素材时务必重新确认授权。先在本地准备好新素材和新清单，核对文件大小、SHA256 和播放兼容性，再用本地构建生成新的来源包。新素材的首次发行要本地打包，先将该自举版本加入 release.yml 的跳过条件，避免远端工作流下载尚未存在的包。像首版一样上传并验证，再让后续版本使用新来源。
- 更新网站预览可在已恢复素材的环境运行 `.\.venv\Scripts\python.exe -m scripts.web_media`。它会重新导出站点图集和示例 GIF，也会替换挥手示例。若想保留窗口实录，先另存 `docs/images/hello.gif`，并在导出后恢复或重新录制。
- 若出现回归，可在 Releases 将上一个可用正式版恢复为 Latest，并在网站标注情况。网页发布错误时，回退对应的网页提交。保留旧标签和旧包，避免破坏已有校验和恢复流程。

## 权限与隐私

工作流使用 GitHub 随任务生成的临时权限。网页只接收 `site/`，构建在公开项目的标准运行器上执行。无需把个人令牌写入代码。保持 Settings → Actions 中的默认安全限制，拒绝陌生来源请求的额外权限。涉及新人物公开、第三方协议变化或新的付费服务时，先重新确认范围。
