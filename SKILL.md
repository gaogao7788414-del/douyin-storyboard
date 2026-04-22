---
name: douyin-storyboard
description: 抖音视频分镜拆解。用户发来抖音视频链接后，自动下载视频、提取元数据（标题/封面/描述/标签）、逐帧截图、生成带截图的分镜稿 Excel。触发词："拆视频"、"分镜稿"、"拆分镜"、"视频拆解"、"storyboard"。
metadata:
  {
    "openclaw": {
      "emoji": "🎬",
      "requires": {
        "bins": ["ffmpeg", "python3"],
        "pip": ["openpyxl", "browser_cookie3"],
        "safari": ["dev-menu", "remote-automation", "js-from-apple-events"]
      },
      "install": [
        { "id": "yt-dlp", "kind": "pip", "package": "yt-dlp" },
        { "id": "openpyxl", "kind": "pip", "package": "openpyxl" },
        { "id": "browser-cookie3", "kind": "pip", "package": "browser_cookie3" }
      ]
    }
  }
---

# 抖音视频分镜拆解

## 流程概览

1. 用户发抖音链接 → 解析视频 ID
2. Safari 打开视频页面 → 提取视频元数据 + 捕获真实视频 URL
3. 下载视频（画面 + 音频）→ 合并为完整 mp4
4. 逐帧截图（每秒 1 帧）→ 封面 + 帧
5. AI 逐帧分析画面内容 → 生成分镜数据
6. 输出：Excel 分镜稿 + README + 项目文件夹
7. **通过 Telegram 发送分镜稿文件给用户**（不可只存本地）

## 依赖

- ffmpeg, python3.14+, openpyxl, browser_cookie3
- Safari：开发者菜单 → 允许来自 Apple Events 的 JavaScript + 允许远程自动化
- 系统权限：完全磁盘访问(node)、辅助功能(Terminal)

## 步骤 1：解析链接，打开 Safari

```
输入: https://v.douyin.com/ASy9k288KVA/ 或 https://www.douyin.com/video/XXXXXXXXX
```

1. 用 yt-dlp 或 requests 跟随重定向拿到最终 URL，提取 `aweme_id`
2. 用 AppleScript 让 Safari 导航到 `https://www.douyin.com/video/{aweme_id}`
3. 等待 8 秒让页面完全加载

## 步骤 2：提取元数据

从 Safari DOM 提取：
- `document.title` → 标题
- `[data-e2e="video-desc"]` → 描述
- `a[href*="hashtag"]` → 标签列表
- `[data-e2e="video-author-name"]` → 作者

## 步骤 3：捕获视频 URL + 下载

抖音视频是 blob URL，需要从 performance entries 中提取真实 CDN 地址。

1. 用 `performance.getEntriesByType('resource')` 过滤 `media-video-avc1` 和 `media-audio-und-mp4a` 的 URL
2. 用 curl 下载视频画面和音频（需加 `Referer: https://www.douyin.com/`）
3. ffmpeg 合并：`ffmpeg -i video.mp4 -i audio.mp4 -c copy output.mp4`

关键 JS 代码（通过 osascript 执行）：
```javascript
performance.getEntriesByType('resource').filter(e =>
  e.name.indexOf('media-video-avc1') > -1 || e.name.indexOf('media-audio-und-mp4a') > -1
).map(e => e.name)
```

## 步骤 4：创建项目结构

所有项目文件存储在固态硬盘工作区：

```
/Volumes/OpenClaw_Media_01/OpenClaw_Workspaces/练功视频拆解/{视频标题}/
├── cover.jpg          # 第一帧封面
├── 分镜稿.xlsx         # 完整分镜稿（3 个 sheet）
├── frames/            # 每秒一帧截图（主体分析用）
│   ├── frame_0s.jpg
│   ├── frame_1s.jpg
│   └── ...
├── frames_dense/      # 前 5 秒密集帧（每 0.25 秒一帧，用于捕捉闪切）
│   ├── frame_0.00s.jpg
│   ├── frame_0.25s.jpg
│   ├── frame_0.50s.jpg
│   └── ...frame_5.00s.jpg
├── video.mp4          # 原始视频文件
└── README.md          # 视频信息 + 标签
```

## 步骤 5：逐帧截图 + AI 分析

### 5a. 常规帧提取（每秒 1 帧）

```bash
ffmpeg -ss {t} -i video.mp4 -frames:v 1 -q:v 3 frames/frame_{t}s.jpg
```

### 5b. 开头密集帧提取（前 5 秒，每 0.25 秒 1 帧）

**关键：抖音/VLOG 视频开头通常有快速闪切（每 0.5-1 秒切换场景），每秒 1 帧会漏掉这些分镜。必须用密集帧捕捉。**

```bash
# 前 5 秒每 0.25 秒一帧（共 21 帧）
for t in 0.00 0.25 0.50 0.75 1.00 1.25 ... 5.00; do
  ffmpeg -ss $t -i video.mp4 -frames:v 1 -q:v 3 frames_dense/frame_{$t}s.jpg
done
```

### 5c. AI 分析流程

1. **先分析密集帧**（frames_dense/）：用 image tool 逐帧对比前 5 秒，识别所有闪切点（场景、镜头、光线变化），输出闪切分段的起止时间
2. **再分析常规帧**（frames/）：每 3 秒取一批帧，用 image tool 分析画面内容（场景、人物动作、字幕）
3. **合并结果**：闪切段落 + 常规分镜段落组合成完整分镜列表
4. 短分镜（<2秒）的截图优先从 frames_dense/ 取帧，确保画面精准

### 5d. 分镜段落划分规则

- 每个分镜 = 一个连续的镜头（场景不变、镜头不变）
- 闪切：同一字幕覆盖下快速切换多个场景 → 每个场景独立一个分镜，场景名加 "闪切·" 前缀
- 时间重叠处理：如果密集帧分析发现 1 秒内有多个分镜，以密集帧结果为准，替换常规帧的粗粒度分段

## 步骤 6：生成 Excel

运行 `scripts/generate_storyboard.py`，生成 3 个 sheet：

### Sheet 1：分镜稿
| 分镜 | 时间 | 时长(秒) | 场景 | 画面描述 | 字幕文案 | 截图 |
|------|------|----------|------|----------|----------|------|

### Sheet 2：视频信息
标题、作者、时长、分辨率、来源链接、描述文案、标签等

### Sheet 3：结构分析
阶段、时间范围、时长、占比、情绪

## 脚本

生成 Excel 时运行：
```bash
python3.14 {skillDir}/scripts/generate_storyboard.py --project-dir {path} --video-path {mp4} --storyboard-data {json}
```

参数说明：
- `--project-dir`: 项目文件夹路径
- `--video-path`: 下载的视频文件路径
- `--storyboard-data`: 分镜 JSON 数据（包含每段的分镜号、时间、场景、描述、字幕）

## 步骤 7：通过 Telegram 发送文件给用户

分镜稿生成完毕后，**必须**将 Excel 文件发送回用户的 Telegram 对话，不能只存本地。

1. 获取 Excel 文件路径：`{project_dir}/分镜稿.xlsx`
2. 检查文件大小：
   - **≤ 50MB**：直接发送文件（Telegram 单文件上限 50MB）
   - **> 50MB**：先用 Python 压缩图片分辨率后重新生成，或拆分为多个文件
3. 发送方式：在回复消息中附带文件，告知用户文件名和项目路径
4. 发送完成后，在消息中简要说明：
   - 视频标题
   - 分镜总数
   - 文件路径（方便电脑端查找）

> **注意：用户可能在户外/手机端，无法访问电脑。文件必须通过 Telegram 送达。**
