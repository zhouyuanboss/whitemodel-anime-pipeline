# 第三方软件与模型

本仓库不包含、也不分发任何模型权重。工作流里的模型文件名都是占位符，请在 `workflows/models.json` 里填写你自己合法获取的文件。使用前请分别阅读并遵守各自的许可。

| 组件 | 用途 | 说明 |
|---|---|---|
| [Blender](https://www.blender.org/) | 白模、预览、深度图 | GPL；本仓库的脚本通过 Blender 的 Python 接口运行 |
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) | 本地运行图片编辑和视频工作流 | GPL-3.0 |
| MiniMax H3 视频模型及其 ComfyUI 节点 | 生成视频 | 请查阅模型发布方的许可与使用条款 |
| H3 Fun ControlNet Union | 深度控制 | 同上 |
| Qwen-Image 编辑模型 | 关键帧编辑 | 请查阅模型发布方的许可 |
| ComfyUI-VideoHelperSuite | 读取控制视频、输出视频 | 见其仓库许可 |
| [RunningHub](https://www.runninghub.ai/) | 云端运行（可选，付费） | 遵守其服务条款 |
| [FFmpeg](https://ffmpeg.org/) | 编码 | LGPL/GPL，取决于你的构建 |
| OpenCV、NumPy、Requests | Python 依赖 | 各自的开源许可 |

如果你使用任何 LoRA，请确认其许可允许你的用途；本仓库的工作流默认不依赖任何 LoRA。
