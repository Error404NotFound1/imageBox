# ImageBox

ImageBox 是一个基于 PySide6 的 macOS 桌面图像生成聊天工具，支持多会话并行管理、可配置 API 地址与密钥、图片高清预览、双击打开原图、缩放查看、消息复制和图片复制。

## 功能

- 多会话管理，适合同时维护多个生成主题
- 自定义 API URL、API Key、模型、尺寸、质量和输出格式
- 支持文本消息复制和图片右键复制
- 图片支持双击打开高清预览，并可放大、缩小、适应窗口
- 输入框支持多行输入，Enter 发送，Shift+Enter 换行
- 生成记录和图片文件会自动持久化保存到本机

## 环境要求

- macOS
- Python 3.13
- `PySide6`
- `requests`

## 本地运行

在项目目录下执行：

```bash
python -m pip install -r requirements.txt
python main.py
```

首次启动后，在 Settings 里填写你的 API URL 和 API Key。

## 打包成 macOS App

项目已经提供 PyInstaller 配置，可以直接生成 `.app`：

```bash
./.venv/bin/python -m PyInstaller --clean --noconfirm ImageBox.spec
```

生成结果会在 `dist/ImageBox.app`。

## 数据存储

应用会把配置、会话历史和图片缓存保存到 macOS 的 AppData 目录下，不会写入仓库目录。

## 安全说明

- 仓库中不包含真实 API Key
- API Key 只会由你在应用设置中手动填写并保存在本机
- `.env.example` 只是示例文件，不要填写真实密钥后再提交

## 说明

如果你只是想直接使用应用，打包完成后可以把 `ImageBox.app` 复制到“应用程序”文件夹中运行。