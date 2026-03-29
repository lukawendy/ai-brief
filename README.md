# AI Brief

`ai-brief` 是一个静态发布仓库，用来承载每天生成的 AI 新闻简报页面。

目标链路：

1. GitHub Actions 定时触发。
2. Action 调用 NAS 上暴露的简报 webhook。
3. webhook 调 DeerFlow 运行 `ai_news_brief` skill。
4. DeerFlow 生成 `index.html`、`archive/YYYY-MM-DD.html`、`run_log.txt`。
5. Action 把这些文件提交回本仓库。
6. GitHub Pages 从 `main` 分支发布站点。

## 仓库结构

```text
.
├── .github/workflows/daily-brief.yml
├── archive/
├── deploy/webhook/
├── docs/architecture.md
├── index.html
├── run_log.txt
└── scripts/fetch_daily_brief.py
```

## GitHub Secrets

需要在仓库里配置这些 Secrets：

- `BRIEF_WEBHOOK_URL`
  - 对外可访问的 webhook 地址
  - 例如 `https://brief.example.com/api/run-daily-brief`
- `BRIEF_WEBHOOK_TOKEN`
  - 调用 webhook 的 Bearer Token

可选 Variables：

- `BRIEF_TIMEZONE`
  - 默认 `Asia/Shanghai`
- `BRIEF_SITE_URL`
  - 发布后的站点地址，例如 `https://lukawendy.github.io/ai-brief`

## GitHub Pages

仓库设置里开启：

- `Settings`
- `Pages`
- `Deploy from a branch`
- `Branch: main / root`

## NAS 侧 webhook

目录：

- [deploy/webhook/app.py](/Users/xialinjuan/.openclaw/workspace/repos/ai-brief/deploy/webhook/app.py)

它负责：

- 校验 Bearer Token
- 调用 DeerFlow LangGraph API
- 下载 thread 的 `outputs/` 产物
- 以 Base64 JSON 返回给 GitHub Actions

部署细节见：

- [docs/architecture.md](/Users/xialinjuan/.openclaw/workspace/repos/ai-brief/docs/architecture.md)
