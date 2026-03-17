# FastAPI 项目说明文档

## 项目简介

这是一个基于 FastAPI 框架开发的模块化项目，支持用户管理、支付管理（支付宝和微信支付）、豆包大模型集成（文字对话、图片生成、视频生成）以及 Celery 异步任务支持。项目采用现代化的技术栈，具有良好的可扩展性和可维护性。

## 技术栈

### 后端
- **框架**：FastAPI 0.104.1
- **数据库**：MySQL 8.0+
- **缓存/消息队列**：Redis 5.0+
- **异步任务**：Celery 5.3.4
- **认证**：JWT (JSON Web Token)
- **ORM**：SQLAlchemy 2.0.23
- **数据验证**：Pydantic 2.5.2
- **部署**：Uvicorn

### 前端
- **框架**：Vue 3
- **构建工具**：Vite
- **路由**：Vue Router
- **状态管理**：Pinia
- **HTTP客户端**：Axios
- **样式**：CSS3

## 项目结构

```
DoubaoProject/
├── main.py              # 主应用入口
├── start.sh             # 启动脚本
├── requirements.txt     # 依赖管理文件
├── .env.example         # 环境变量示例文件
├── README.md            # 项目说明文档
├── app/                 # 后端应用目录
│   ├── __init__.py
│   ├── config/          # 配置管理
│   │   ├── __init__.py
│   │   └── settings.py  # 应用配置
│   ├── database/        # 数据库相关
│   │   ├── __init__.py
│   │   ├── base.py      # 基础模型
│   │   └── session.py   # 数据库会话
│   ├── users/           # 用户管理模块
│   │   ├── __init__.py
│   │   ├── models.py    # 数据库模型
│   │   ├── schemas.py   # 数据模型
│   │   ├── auth.py      # 认证功能
│   │   └── routes.py    # API路由
│   ├── payments/        # 支付管理模块
│   │   ├── __init__.py
│   │   ├── models.py    # 数据库模型
│   │   ├── schemas.py   # 数据模型
│   │   ├── services.py  # 支付服务
│   │   └── routes.py    # API路由
│   ├── ai/              # 豆包大模型集成模块
│   │   ├── __init__.py
│   │   ├── models.py    # 数据库模型
│   │   ├── schemas.py   # 数据模型
│   │   ├── services.py  # AI服务
│   │   └── routes.py    # API路由
│   └── celery/          # 异步任务支持模块
│       ├── __init__.py   # Celery初始化
│       └── tasks.py      # 任务定义
└── frontend/            # 前端应用目录
    ├── index.html       # HTML入口文件
    ├── package.json     # 前端依赖管理
    ├── vite.config.js   # Vite配置
    └── src/             # 前端源码
        ├── main.js      # 前端应用入口
        ├── App.vue      # 根组件
        ├── router/       # 路由配置
        ├── views/        # 页面组件
        ├── components/   # 通用组件
        ├── api/          # API请求
        └── store/        # 状态管理
```

## 核心功能

### 1. 用户管理模块

- **用户注册**：支持新用户注册
- **用户登录**：基于 JWT 的认证机制
- **用户信息管理**：支持查询和更新用户信息
- **权限控制**：区分普通用户和管理员权限

### 2. 支付管理模块

- **支付宝集成**：支持支付宝支付
- **微信支付集成**：支持微信支付
- **支付状态管理**：跟踪支付状态变化
- **退款功能**：支持支付退款

### 3. 豆包大模型集成

- **文字对话生成**：基于豆包大模型的文字生成
- **图片生成**：基于豆包大模型的图片生成
- **视频生成**：基于豆包大模型的视频生成
- **AI 请求历史**：记录用户的 AI 请求历史

### 4. Celery 异步任务

- **AI 生成任务**：异步处理 AI 生成请求
- **支付回调处理**：异步处理支付回调
- **邮件发送**：异步发送邮件

## 快速开始

### 1. 环境准备

- **后端**：Python 3.9+, MySQL 8.0+, Redis 5.0+
- **前端**：Node.js 18+, npm 9+

### 2. 安装依赖

#### 后端依赖
```bash
pip install -r requirements.txt
```

#### 前端依赖
```bash
cd frontend
npm install
```

### 3. 配置环境变量

复制环境变量示例文件并根据实际情况修改：

```bash
cp .env.example .env
# 编辑 .env 文件，填写相应的配置
```

### 4. 启动应用

#### 后端启动
使用启动脚本启动后端应用和 Celery worker：

```bash
chmod +x start.sh
./start.sh
```

#### 前端启动
在前端目录中启动开发服务器：

```bash
cd frontend
npm run dev
```

### 5. 访问应用

- **前端应用**：http://localhost:3000
- **API 文档**：
  - Swagger UI: http://localhost:8000/docs
  - ReDoc: http://localhost:8000/redoc

## API 端点

### 用户管理

- `POST /api/users/token` - 获取访问令牌
- `POST /api/users/` - 创建新用户
- `GET /api/users/me` - 获取当前用户信息
- `GET /api/users/` - 获取用户列表（管理员）
- `GET /api/users/{user_id}` - 获取指定用户信息（管理员）
- `PUT /api/users/{user_id}` - 更新用户信息（管理员）
- `DELETE /api/users/{user_id}` - 删除用户（管理员）

### 支付管理

- `POST /api/payments/` - 创建支付
- `GET /api/payments/me` - 获取当前用户的支付记录
- `GET /api/payments/` - 获取所有支付记录（管理员）
- `GET /api/payments/{payment_id}` - 获取指定支付记录
- `POST /api/payments/callback` - 处理支付回调
- `POST /api/payments/{payment_id}/refund` - 处理退款

### AI 集成

- `POST /api/ai/text/generate` - 生成文字
- `POST /api/ai/image/generate` - 生成图片
- `POST /api/ai/video/generate` - 生成视频
- `GET /api/ai/requests/me` - 获取当前用户的 AI 请求记录
- `GET /api/ai/requests/` - 获取所有 AI 请求记录（管理员）
- `GET /api/ai/requests/{request_id}` - 获取指定 AI 请求记录

## 部署说明

### Docker 部署（推荐）

1. **环境准备**：安装 Docker 和 Docker Compose
2. **配置文件**：确保 `.env` 文件中的配置正确
3. **启动服务**：在项目根目录执行以下命令
   ```bash
   docker-compose up -d
   ```
4. **访问应用**：
   - 前端应用：http://localhost:3000
   - API 文档：http://localhost:8000/docs

### 传统部署

#### 生产环境部署

1. **配置环境变量**：确保 `.env` 文件中的配置适合生产环境
2. **数据库配置**：使用生产环境的 MySQL 数据库
3. **Redis 配置**：使用生产环境的 Redis 服务
4. **启动方式**：使用进程管理工具（如 Supervisor）管理应用和 Celery worker
5. **Nginx 配置**：使用 Nginx 作为反向代理

#### 开发环境设置

1. **启用热重载**：启动脚本中已配置 `--reload` 参数
2. **调试模式**：FastAPI 默认启用调试模式
3. **数据库迁移**：使用 Alembic 进行数据库迁移

## 注意事项

1. **安全配置**：在生产环境中，确保 `SECRET_KEY` 是一个强随机字符串
2. **CORS 配置**：在生产环境中，应该设置具体的域名，而不是使用通配符
3. **数据库连接**：确保数据库连接字符串正确配置
4. **API 密钥**：确保豆包 API 密钥等敏感信息安全存储
5. **日志管理**：在生产环境中，配置合适的日志级别和存储方式

## 贡献指南

1. **代码风格**：遵循 PEP 8 代码风格
2. **提交规范**：使用语义化提交信息
3. **测试**：为新功能添加测试用例
4. **文档**：更新相关文档

## 许可证

MIT License
