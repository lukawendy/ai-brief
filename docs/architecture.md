# 架构说明

## 目标

让 `ai-brief` 仓库只负责：

- 承载最终静态页面
- 保存每日归档
- 由 GitHub Pages 发布

内容生成则放在 NAS 上的 DeerFlow。

## 数据流

```text
GitHub Actions (schedule / manual)
  -> brief webhook (Bearer token)
  -> DeerFlow LangGraph run
  -> thread outputs/index.html
  -> webhook 下载 artifacts
  -> GitHub Actions 写回仓库
  -> GitHub Pages 发布
```

## 为什么不在 NAS 上 git clone 仓库

NAS 更适合跑生成器，不适合做发布源代码机：

- 减少 Git 凭据管理
- 减少在 NAS 上安装开发工具
- 定时、提交、Pages 发布都交给 GitHub

## webhook 契约

请求：

```json
{
  "date": "2026-03-29",
  "timezone": "Asia/Shanghai",
  "mode": "ultra",
  "site_url": "https://lukawendy.github.io/ai-brief"
}
```

响应：

```json
{
  "ok": true,
  "thread_id": "uuid",
  "date": "2026-03-29",
  "files": [
    {
      "path": "index.html",
      "content_base64": "..."
    },
    {
      "path": "archive/2026-03-29.html",
      "content_base64": "..."
    },
    {
      "path": "run_log.txt",
      "content_base64": "..."
    }
  ]
}
```

## 外网访问要求

GitHub Actions 不能访问你的局域网 `192.168.x.x` 地址。

所以 `BRIEF_WEBHOOK_URL` 必须是外部可访问的地址，例如：

- Cloudflare Tunnel
- Tailscale Funnel
- 反向代理 + 域名

## DeerFlow 运行要求

NAS 上需要：

- 已经部署好的 DeerFlow
- 已安装的 `ai_news_brief` custom skill
- `TAVILY_API_KEY`
- 能正常访问外部网页

## 后续增强

- 给 webhook 增加 IP allowlist
- 支持人工触发 `workflow_dispatch`
- 将 `thread_id` 和生成日志记录到 `run_log.txt`
- 支持失败邮件或 GitHub Issue 通知
