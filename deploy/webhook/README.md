# Brief Webhook

这是部署在 NAS 或物理机上的最小 webhook 层。

作用：

- 对外暴露一个可鉴权的 HTTP 接口
- 校验 `Bearer` token
- 调用 DeerFlow 生成每日简报
- 下载 `outputs/` 里的最终产物
- 把内容以 Base64 JSON 返回给 GitHub Actions

## 环境变量

- `BRIEF_WEBHOOK_TOKEN`
  - GitHub Actions 调用 webhook 时使用
- `DEERFLOW_BASE_URL`
  - DeerFlow 对外地址，例如 `http://192.168.1.15:3006`
- `DEERFLOW_MODEL_NAME`
  - 默认模型名

## 本地运行

```bash
cd deploy/webhook
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export $(grep -v '^#' .env | xargs)
uvicorn app:app --host 0.0.0.0 --port 8090
```

## Docker 运行

```bash
cd deploy/webhook
cp .env.example .env
docker build -t ai-brief-webhook .
docker run --rm -p 8090:8090 --env-file .env ai-brief-webhook
```

## 对 GitHub Actions 暴露

GitHub Actions 无法访问局域网地址，所以需要一个公网入口：

- Cloudflare Tunnel
- Tailscale Funnel
- 反向代理 + 域名

然后把该地址配置成仓库 Secret：

- `BRIEF_WEBHOOK_URL`
