# KOL 数据监测网页

## 运行

```powershell
cd "C:\Users\Og\Documents\New project\kol_monitor_github_upload"
& "C:\Users\Og\Documents\New project\codex_n8n_blogger_summary\.venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

## 当前功能

- 打开页面后直接进入监测台。
- 添加 KOL 名称、平台、频道链接和标签。
- 筛选单个 KOL 或查看全部 KOL。
- 查看总播放量、总评论数、粉丝数、视频数和最近抓取历史。
- 查看近 30 天更新视频的播放量、评论数，以及相对上一条更早视频的趋势。
- 扫描越南语 YouTube 竞品视频，按频道去重输出博主名单。

## YouTube 真实抓取

在 `.env` 中配置：

```text
YOUTUBE_API_KEY=你的 YouTube Data API key
```

配置后，YouTube 链接支持：

```text
https://www.youtube.com/channel/UC...
https://www.youtube.com/@handle
```
