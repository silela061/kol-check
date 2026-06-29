# KOL Check

本项目是一个本地运行的 YouTube KOL / 竞品监测工具。配置 YouTube Data API Key 后，可以批量导入频道、查看博主近期视频表现、扫描竞品合作视频，并按关键词发现潜在 KOL。

## 主要功能

- 批量导入 YouTube 频道链接，支持粘贴、txt、csv、xlsx。
- 查看博主普通视频和直播表现，Shorts 不纳入普通视频统计。
- 展示粉丝数、播放量、评论数、点赞数、最近更新时间。
- 点击博主名称进入独立详情页，查看具体视频链接和趋势对比。
- 汇总近 7 天导入博主正在游玩的游戏，参与博主越多字体越大。
- 按竞品词搜索频道，并按国家或地区筛选。
- 与已导入博主关联，若导入博主在所选时间内命中竞品，会在竞品列标红。
- 按关键词搜索 KOL，支持“任一关键词”或“同时满足全部关键词”。

## 本地运行

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

复制环境变量模板：

```powershell
copy .env.example .env
```

在 `.env` 中填写：

```text
YOUTUBE_API_KEY=你的 YouTube Data API Key
```

启动服务：

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

## 上传 GitHub 前注意

不要上传这些本地文件：

- `.env`
- `.venv/`
- `data/`
- `__pycache__/`
- `uvicorn.*.log`

项目已在 `.gitignore` 中排除这些内容。`.env.example` 可以上传，因为里面不包含真实 API Key。

## 部署

项目包含 `Dockerfile` 和 `render.yaml`，可以部署到 Render。部署时请在平台环境变量中配置 `YOUTUBE_API_KEY`，不要把真实 Key 写入仓库。
