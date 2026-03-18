# AI-Test

一个基于 FastAPI + Vue 3 + Celery 的 AI 应用示例项目，包含用户系统、支付模块，以及 AI 文本生成、文生图、生成视频能力。

当前版本里，图片生成和视频生成已经改成 Celery 异步任务：
- 用户提交后会立即拿到任务编号
- 前端会显示“生成中”状态
- 任务完成后会自动提示成功并展示结果

## 技术栈

### 后端
- FastAPI
- SQLAlchemy
- Celery
- Redis
- MySQL
- Uvicorn

### 前端
- Vue 3
- Vue Router
- Axios
- Vite

## 目录结构

```text
AI-Test/
├── app/                  # 后端应用代码
├── frontend/             # 前端应用代码
├── main.py               # FastAPI 入口
├── start.sh              # 一键启动脚本
├── requirements.txt      # 后端依赖
├── .env.example          # 环境变量示例
└── README.md
```

## 环境要求

- Python 3.9+
- Node.js 18+
- npm 9+
- Redis 5+
- MySQL 8+

## 安装依赖

### 1. 后端依赖

```bash
pip install -r requirements.txt
```

### 2. 前端依赖

```bash
cd frontend
npm install
cd ..
```

## 环境变量

先复制示例配置：

```bash
cp .env.example .env
```

然后按实际情况填写 `.env`，至少要保证下面这些配置可用：

```env
DATABASE_URL=...
SECRET_KEY=...
CELERY_BROKER_URL=redis://...
CELERY_RESULT_BACKEND=redis://...
JIMENG_ACCESS_KEY=...
JIMENG_SECRET_KEY=...
```

如果要使用文生图 / 生成视频，Redis 必须可用，因为 Celery 会通过它分发异步任务。

## 启动项目

### 推荐方式：一键启动

项目根目录下的 `start.sh` 会同时启动：
- FastAPI 后端
- Celery worker
- Vue 前端开发服务器

执行方式：

```bash
chmod +x start.sh
./start.sh
```

默认地址：
- 前端：http://localhost:3000
- 后端：http://localhost:8000
- Swagger 文档：http://localhost:8000/docs
- ReDoc：http://localhost:8000/redoc

### 可选环境变量

你也可以在启动前覆盖默认端口：

```bash
BACKEND_PORT=8001 FRONTEND_PORT=3001 ./start.sh
```

支持的变量：
- `BACKEND_HOST`
- `BACKEND_PORT`
- `FRONTEND_HOST`
- `FRONTEND_PORT`
- `CELERY_LOG_LEVEL`

## 手动启动方式

如果你想分开调试，也可以分别启动。

### 1. 启动后端

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. 启动 Celery worker

```bash
celery -A app.celery.celery_app worker --loglevel=info
```

### 3. 启动前端

```bash
cd frontend
npm run dev -- --host 0.0.0.0 --port 3000
```

## AI 功能说明

### 文本生成
- 同步返回结果

### 图片生成
- 通过 Celery 异步执行
- 提交后接口会立即返回 `request_id`
- 前端会轮询任务状态，并显示“生成中 / 生成成功 / 生成失败”

### 视频生成
- 通过 Celery 异步执行
- 提交后接口会立即返回 `request_id`
- 前端会轮询任务状态，并在完成后自动加载视频预览

## 关键接口

### AI 接口
- `POST /api/ai/text/generate`：生成文本
- `POST /api/ai/image/generate`：提交图片生成任务
- `POST /api/ai/video/generate`：提交视频生成任务
- `GET /api/ai/requests/{request_id}/status`：查询任务状态
- `GET /api/ai/image/history`：获取图片历史
- `GET /api/ai/video/history`：获取视频历史

## 常见问题

### 1. 提交生成任务后一直没有结果
请先检查：
- Redis 是否正常运行
- Celery worker 是否已经启动
- `.env` 中的 `CELERY_BROKER_URL` 和 `CELERY_RESULT_BACKEND` 是否正确

### 2. 前端能打开，但生成一直失败
请检查：
- `.env` 里的即梦 / 火山引擎相关密钥是否正确
- 后端日志和 Celery worker 日志是否有报错

### 3. `start.sh` 启动后按 Ctrl+C 无法退出
当前脚本已经做了统一清理；如果你之前有手动启动过旧进程，先手动结束旧的 `uvicorn`、`celery`、`vite` 进程再重试。

## 开发说明

- 前端接口代理配置在 `frontend/vite.config.js`
- AI 页面在 `frontend/src/views/AiView.vue`
- AI 后端路由在 `app/ai/routes.py`
- Celery 任务定义在 `app/celery/tasks.py`

## License

MIT