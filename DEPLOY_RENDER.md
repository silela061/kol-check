# 部署到 Render

## 你需要准备

- 一个 GitHub 账号
- 一个 Render 账号
- YouTube Data API Key

## 1. 上传项目到 GitHub

把 `codex_n8n_blogger_summary` 这个文件夹作为一个 GitHub 仓库上传。

不要上传这些内容：

- `.env`
- `.venv/`
- `data/`

项目里已经配置了 `.gitignore` 和 `.dockerignore` 来避免把这些本地文件带上去。

## 2. 在 Render 创建服务

1. 打开 Render Dashboard
2. 选择 New
3. 选择 Blueprint 或 Web Service
4. 连接刚上传的 GitHub 仓库
5. 如果使用 Blueprint，Render 会读取 `render.yaml`
6. 如果手动创建 Web Service，选择 Docker 部署

## 3. 配置环境变量

在 Render 的 Environment 里配置：

```text
YOUTUBE_API_KEY=你的 YouTube API Key
DATA_DIR=/var/data
ALLOW_ORIGINS=*
USE_AI_SUMMARY=false
OPENAI_MODEL=gpt-4o-mini
```

不要把 YouTube API Key 写进 GitHub。

## 4. 持久化数据

`render.yaml` 已经配置了 1GB 持久磁盘：

```text
mountPath: /var/data
```

KOL 数据会保存到：

```text
/var/data/kol_monitor.json
```

## 5. 发布

Render 构建完成后会给你一个类似这样的地址：

```text
https://kol-monitor.onrender.com
```

把这个地址发给别人，他们直接用浏览器打开即可，不需要 PowerShell。

## 备注

当前版本的邮箱登录是本地会话登录，适合小范围内部使用。正式多人长期使用时，建议下一步升级为验证码登录或账号密码登录，并把 JSON 存储换成 PostgreSQL。
