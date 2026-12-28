# 组件、源代码与构建信息

发行包内的 source 文件夹提供桌面应用的可编辑源代码、测试和打包脚本。复制程序目录下的 skins 到 source 目录，然后使用 Python 3.12 x64 安装 requirements.txt 中的依赖，运行 python silk.py。构建时需要 NSIS 3.11，将 MAKENSIS 指向 makensis.exe 后在源码目录执行 packaging/build.ps1。原作出处、代码和独立人物素材的范围见 NOTICE.md。第三方许可原文随二进制文件一并提供。

使用动态链接的 Qt 库，可以替换兼容的 Qt 库以供调试和修改。Qt 组件来自未修改的 PyQt6-Qt6 官方轮子，含 Qt Base、Qt SVG、图像格式插件及其依赖。保留用户在适用许可下替换、调试和逆向分析修改版库的权利。无需签名密钥即可构建和运行自己的版本。

## 对应上游源代码

- [CPython 3.12.14](https://www.python.org/ftp/python/3.12.14/Python-3.12.14.tar.xz) · PSF
- [NSIS 3.11](https://sourceforge.net/projects/nsis/files/NSIS%203/3.11/) · 安装器
- [Qt 6.12.1 全部源代码](https://download.qt.io/archive/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz) · LGPLv3 / GPL，Qt 库来源为 PyQt6-Qt6 6.12.1
- [OpenCV 5.1.0](https://github.com/opencv/opencv/tree/5.1.0) · Apache-2.0。未携带视频解码的 FFmpeg 插件。

下列链接指向与本版依赖相同版本的源码包，附 SHA256。PyQt6 采用 GPLv3，PyQt6-sip 与 psutil 采用 BSD 许可，NumPy 和 Pillow 的附带库以发行包中的版权声明为准。PyInstaller 适用 GPL 与其启动器例外。

- [PyQt6 6.12.2](https://files.pythonhosted.org/packages/7d/3a/3292d889d083f3edc9604d1a3d9c9b8d418239657c81eb93d55922cc0ae3/pyqt6-6.12.2.tar.gz) · `204397b3bdb604f675f196701136891aad757484945b76a69d6545819d07c903`
- [PyQt6-sip 13.13.2](https://files.pythonhosted.org/packages/b3/7d/a0793b5d2c3554f2b746c8d48af9eefe8fcb97ed5f6c77f9aa66073eb601/pyqt6_sip-13.13.2.tar.gz) · `a71f0dee08c8a89399bb7c1573de04a54a8c72eeef14cc21385b8a3c11976efa`
- [numpy 2.5.5](https://files.pythonhosted.org/packages/4e/3a/8770c288c47f0b5c2a786d3c20e79f66fd245f2d42cd232d7cd5e00e83e5/numpy-2.5.5.tar.gz) · `5cddc243c75114ba845f01b1f87aca1572dbf7b6c2d88636ed3e1d2bccd7f1bf`
- [Pillow 12.3.0](https://files.pythonhosted.org/packages/1c/3d/bb7fca845737cf9d7dbde16ed1843984665ff2e0a518f5db43e77ec540b9/pillow-12.3.0.tar.gz) · `3b8182a766685eaa002637e28b4ec8d6b18819a0c71f579bf0dbaa5830297cce`
- [psutil 7.2.2](https://files.pythonhosted.org/packages/aa/c6/d1ddf4abb55e93cebc4f2ed8b5d6dbad109ecb8d63748dd2b20ab5e57ebe/psutil-7.2.2.tar.gz) · `0746f5f8d406af344fd547f1c8daa5f5c33dbc293bb8d6a16d80b4bb88f59372`
- [opencv-python 5.1.0.95](https://files.pythonhosted.org/packages/24/a2/97d6867da049747d3cd39ddddbe31d421eec42a2f4edadd2e20d5a84b1da/opencv_python-5.1.0.95.tar.gz) · `3d4a901a458e9503c92610f237850cfc970c66b3f1cc94f45f2942715280ebab`
- [pyinstaller 6.22.3](https://files.pythonhosted.org/packages/63/41/f90302845945abd4ed647933ff5ee7c6ac93983187be67f897b6cb613331/pyinstaller-6.22.3.tar.gz) · `05eb2f5615503e72939a7224d68b4aff572c6b0438ee4a17d0a4b481f399362d`

## 核对随附文件

安装目录的 licenses 按组件保留了许可文件和子目录。NumPy 的多份同名文件分别位于原组件的子目录中。PyInstaller 的启动器例外见 licenses/pyinstaller。Windows 和 Microsoft 运行库仍使用其原有条款。开源依赖的许可不包含独立的人物素材。
