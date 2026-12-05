# whitemodel-anime-pipeline

**用 3D 白模控制 AI 动画的节奏、机位和动作。**

AI 视频模型很会画画，但不会导演：只给一张首帧或几张关键帧时，它自己决定人怎么走、什么时候停、镜头怎么动，结果常常节奏拖沓、动作接不上、背景中途变样。

这套流程把导演的工作交还给人：先在 Blender 里用白模把每个镜头的动作和机位一帧一帧做出来，再把白模渲成深度视频，逐帧控制视频模型；画面外观则由按白模画出来的关键帧锁定。

```
白模（Blender）──► 深度控制视频 ─┐
       │                          ├─► 出片包 ─► 检查 ─► 生成视频 ─► 出片检查 ─► 本地后期
       └─► 预览 ─► 关键帧（同机位）─┘
                                    ▲
             规则库：每次打回都沉淀成一条规则，下次自动检查
```

[English summary below](#english-summary)

## 能做什么

| 步骤 | 做什么 | 花钱吗 |
|---|---|---|
| 白模 | 在场景模型里摆人偶、做动作、设机位，一条连续的动作时间线驱动所有镜头 | 不花 |
| 深度控制视频 | 人偶融合成光滑人形，逐帧渲深度图，帧数自动补到 17n+5 | 不花 |
| 关键帧 | 从白模同一帧画关键帧；首尾帧从同一张图派生，背景逐像素一致；局部修改只贴回变化区域 | 本地 ComfyUI，不花 |
| 出片包 | 控制视频 + 每个切点一张关键帧锚点 + 参考图 + 分段提示词，组装成 MiniMax H3 工作流 | 不花 |
| 提交前检查 | 帧数、尺寸、锚点顺序、连线、提示词规则、防止重复提交 | 不花 |
| 生成视频 | 在 RunningHub 云端运行，每个包只提交一次，失败不自动重试 | **付费** |
| 出片检查 | 黑帧、切点、锚点帧与关键帧是否一致、音轨，生成联系表 | 不花 |
| 本地后期 | 颜色对齐关键帧、突然加速、撞击闪帧和震动、灯光逐段亮起、高质量编码 | 不花 |
| 规则进化 | 把导演的每次打回写成规则，下次在检查里自动报出来 | 不花 |

## 快速开始

需要 Python 3.10+、Blender 4.2+、ffmpeg。生成关键帧需要本地 ComfyUI；生成视频需要 RunningHub 账号（可选）。

```bash
git clone https://github.com/<你>/whitemodel-anime-pipeline
cd whitemodel-anime-pipeline
pip install -r requirements.txt
cp .env.example .env                                  # 按需填写
cp workflows/models.example.json workflows/models.json # 填你自己的模型文件名
```

先跑不需要任何模型的示例，看清楚流程：[examples/mannequin_demo](examples/mannequin_demo/README.md)。

## 命令

```bash
python -m wap pack   <镜头.json>          # 打出片包
python -m wap check  <出片包>             # 提交前检查
python -m wap submit <出片包>             # 只检查，不花钱
python -m wap submit <出片包> --confirm   # 真正提交（付费，每个包一次）
python -m wap wait   <出片包>             # 等结果并下载
python -m wap qa     <视频或图片> [--package <出片包>]   # 出片后检查
python -m wap learn  --title ... --scope ... --reason ... --fix ... [--pattern 正则]
```

## 文档

1. [白模与深度控制视频](docs/01_白模.md)
2. [关键帧](docs/02_关键帧.md)
3. [出片包与生成](docs/03_出片.md)
4. [本地后期](docs/04_后期.md)
5. [规则进化](docs/05_规则进化.md)
6. [规则清单](docs/rules.md)

## 不包含什么

本仓库只有流程和代码：不分发任何模型权重、LoRA、角色设定或作品素材。工作流里的模型都用占位名，请从各自的官方渠道获取并遵守其许可，见 [THIRD_PARTY.md](THIRD_PARTY.md)。

## 许可

Apache License 2.0，见 [LICENSE](LICENSE)。

---

## English summary

**Use a 3D white-box (blockout) animation to direct AI video.** Video models draw well but direct poorly: given only keyframes they invent their own pacing, blocking and camera moves. This pipeline animates every shot as a simple Blender blockout, renders it as a per-frame depth control video (Fun ControlNet for MiniMax H3), pins a keyframe drawn from the same blockout frame at every cut, and checks everything locally before a paid submission. Every director note can be turned into a rule (`python -m wap learn`) that is checked automatically next time.

Includes: blockout depth rendering with fused smooth mannequins, 17n+5 frame packaging, keyframe derivation that keeps backgrounds pixel-identical within a shot, single-submit safety with receipts, post-generation QA, and local finishing effects (colour matching, speed ramp, impact frames, lights-on). No model weights or LoRAs are distributed.
