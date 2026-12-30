# 花间絮语 · Elysia

面向个人使用的角色聊天 Web 应用。默认角色以《崩坏3》中的爱莉希雅为原型。每天第一次打开网页时，她会先打招呼。同一天再次打开，可以接着上次的话题聊。

项目提供 Windows 本地运行方式。前端使用 React、TypeScript、Vite 和 Tailwind CSS，后端使用 FastAPI 和 SQLite。

## 聊天与记忆

- **聊天记录**保存在本机。刷新页面或重启服务后，仍可查看之前的对话。
- **自动总结**在接入模型后启用。每满六轮对话，后台会尝试生成摘要，提取个人经历、偏好和双方的约定。
- **记忆检索**会结合当前话题、重要程度、时间和近期引用情况挑选相关内容。较久远的记忆可能更少被提起，原始记录仍会保留。

点击聊天页右上角的「记忆」可以管理以下内容。

| 栏目 | 可以做什么 |
| --- | --- |
| 长期记忆 | 按个人记忆或共同记忆筛选，查看并确认删除单条记忆。页面不提供手动新增或编辑 |
| 我的资料 | 修改昵称、兴趣和偏好 |
| 对话摘要 | 查看最新摘要、待总结轮数和后台任务状态 |

删除一条长期记忆不会清除聊天原文或已有摘要。如果相同内容仍在近期对话或摘要中，角色仍有可能提到它。

## 在 Windows 上运行

安装 Git、Node.js 24 和 Python 3.12。在 PowerShell 中运行以下命令。

```powershell
git clone https://github.com/ys8898/Elysia.git
cd Elysia
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd ci
npm.cmd run build
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

打开 [本地聊天页面](http://127.0.0.1:8765)。首次运行无需密钥。演示模式使用预设台词，自动总结暂停。按 Ctrl+C 停止服务。下次启动只需在项目根目录执行最后一条命令。

### 接入硅基流动

首次配置时，在项目根目录运行以下命令。如果已有 `backend/.env`，直接编辑该文件即可。

```powershell
Copy-Item backend/.env.example backend/.env
notepad backend/.env
```

填写自己的 API 密钥和账号可用的模型 ID。以下模型仅作为配置示例。

```dotenv
SILICONFLOW_API_KEY=替换为你的密钥
SILICONFLOW_MODEL=deepseek-ai/DeepSeek-V4.1-Flash
CHARACTER_ID=elysia
```

保存后重启后端并刷新网页。密钥和模型 ID 缺少任意一项时，应用会使用演示模式。聊天和后台总结都可能产生 API 费用。

## 隐私与备份

- 默认数据库是项目根目录的 `chat.db`。服务没有用户登录隔离，连接同一服务的浏览器共享当前角色的数据。建议只监听本机地址。
- 接入模型后，聊天请求会向硅基流动发送角色设定、个人资料、摘要、相关记忆、最近最多六轮对话和当前消息。后台总结也会发送待处理的对话内容。
- 后端启动时自动迁移数据库。更新前请停止服务，将各角色的数据库复制到项目目录之外。请勿公开密钥、数据库或备份文件。

## 自定义角色

1. 将 [elysia.toml](backend/characters/elysia.toml) 复制为 `backend/characters/lin.toml`。文件名去掉扩展名后即为角色 ID，使用小写字母或数字开头，后续可包含下划线和短横线。
2. 修改 `name`、`alias` 和 `persona`。首次及再次见面的问候分别由 `first` 和 `returning` 控制，演示台词由 `demo` 和 `comfort` 控制。
3. 如需更换立绘，将图片放入 `public`，例如将 `public/lin.png` 对应的 `portrait` 设为 `/lin.png`，然后重新执行 `npm.cmd run build`。
4. 在 `backend/.env` 中设置 `CHARACTER_ID=lin`，重启后端并刷新页面。

每次运行加载一个角色。默认配置下，`lin` 的数据保存在 `chat.db.lin.db`。切回 `elysia` 即可继续原来的对话。只调整语气时，保留原角色 ID 即可沿用资料和记忆。

## 开发与测试

保持后端运行在 8765 端口。在另一个 PowerShell 窗口进入项目根目录，执行 `npm.cmd run dev`，打开 Vite 输出的地址。开发服务器会将 `/api` 请求转发到后端。接口文档位于 [Swagger UI](http://127.0.0.1:8765/docs)。

| 模块 | 入口 |
| --- | --- |
| 聊天界面与记忆面板 | [main.tsx](main.tsx)、[MemoryPanel.tsx](MemoryPanel.tsx) |
| 问候时机与角色配置 | [greetings.py](backend/greetings.py)、[characters](backend/characters) |
| 对话上下文与模型调用 | [context.py](backend/context.py)、[provider.py](backend/provider.py) |
| 记忆检索与读写 | [retrieval.py](backend/retrieval.py)、[memory_api.py](backend/memory_api.py)、[memory_store.py](backend/memory_store.py) |
| 自动总结与失败重试 | [summary.py](backend/summary.py)、[summary_jobs.py](backend/summary_jobs.py) |

运行后端测试和前端生产构建。

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm.cmd run build
```

## 调整关系成长和聊天语气

修改配置后重启后端。每个角色独立积累亲近度，长时间不聊天不会扣分。聊天界面不展示分数。演示模式使用固定台词，接入模型后才能体验语气变化。

| 想调整的效果 | 配置位置 | 调整方法 |
| --- | --- | --- |
| 每轮增长速度 | [growth.toml](backend/growth.toml) 的 `tiers` | `threshold` 是该档最低分，`points` 是每轮基础奖励。可以增删档位 |
| 每天的增长节奏 | 同一文件的顶部 | `daily_cap` 限制每日总分，`first_turn_bonus` 控制当天首轮额外奖励，`cooldown_seconds` 限制连续聊天计分频率 |
| 共同记忆奖励 | 同一文件的顶部 | 自动总结新增的共同记忆达到 `min_importance` 时奖励 `shared_bonus`，占用原聊天日期的额度。日期按 `utc_offset_hours` 划分 |
| 多久改变语气 | 同一文件的 `[stages]` | 初识、熟悉、亲近、默契四个下限从 0 严格递增，包含临界值 |
| 角色如何表达亲近 | [角色文件](backend/characters/elysia.toml) 的 `[friendship]` | 分别编辑 `initial`、`familiar`、`close`、`attuned`。旧角色可省略整段并沿用原人格 |

例如，将 `familiar` 从 40 调到 30，累计 35 分的角色重启后就会使用“熟悉”描述，每轮奖励保持不变。调高阶段门槛可能使语气回到较早阶段。调整奖励不会重算历史分数。

每轮请求按发送前已保存的亲近度选取一条描述，与固定人格一起交给模型。当前轮获得的分数从下一轮起生效。阶段只影响朋友之间的相处方式，不能作为共同经历的依据。
