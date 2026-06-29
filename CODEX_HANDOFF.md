# Codex Handoff

这个项目是一个本地 KOL YouTube 数据监测网页。

## Codex 应该做什么

1. 检查当前目录是否是项目根目录，应该包含 `main.py`、`requirements.txt`、`static/`。
2. 检查是否存在 `.env`。
3. 如果没有 `.env`，从 `.env.example` 创建，并提示用户填入 `YOUTUBE_API_KEY`。
4. 创建 `.venv`，安装 `requirements.txt`。
5. 启动服务：

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

6. 告诉用户打开：

```text
http://127.0.0.1:8000
```

## 不要做什么

- 不要把 `.env` 上传到 GitHub。
- 不要把 `.venv/` 上传到 GitHub。
- 不要把 `data/` 上传到 GitHub，除非用户明确想共享测试数据。
- 不要把用户的 YouTube API Key 写进 README。

## 主要文件

- `main.py`：FastAPI 后端、YouTube 抓取、趋势计算、本地 JSON 存储。
- `static/index.html`：网页结构。
- `static/app.js`：前端交互和表格渲染。
- `static/styles.css`：页面样式。
- `.env.example`：环境变量模板。
- `requirements.txt`：Python 依赖。

## 趋势逻辑

近 30 天视频按发布时间从新到旧排序：

- 最新视频对比上一条更旧视频。
- 第二新视频对比第三新视频。
- 最旧视频没有更早视频可比，显示无对比。
