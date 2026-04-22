# 🎬 douyin-storyboard

抖音视频分镜拆解 Skill，用于 [OpenClaw](https://github.com/openclaw/openclaw)。

## 功能

用户发来抖音视频链接后，自动完成：
1. 下载视频（通过 Safari 自动化提取）
2. 逐帧截图（常规帧 + 前5秒密集帧捕捉闪切）
3. AI 逐帧分析画面内容
4. 生成带截图的分镜稿 Excel（3个sheet）
5. **通过 Telegram 发送分镜稿文件给用户**

## 安装

```bash
# ClawHub（待服务恢复后）
npx clawhub install douyin-storyboard

# 或手动
git clone https://github.com/gaogao7788414-del/douyin-storyboard.git
# 将 douyin-storyboard 文件夹放入你的 skills/ 目录
```

## 依赖

- Python 3.14+
- ffmpeg
- openpyxl, yt-dlp, browser_cookie3
- Safari：开发者菜单 → 允许远程自动化

## 触发词

`拆视频`、`分镜稿`、`拆分镜`、`视频拆解`、`storyboard`

## License

MIT-0
