# 花间絮语 · 第一课

## 需求与验收

单人使用，目标平台 Windows，先交付 Web 版。打开页面后角色先开口，同一天刷新保留对话，隔天新增一条问候。输入“今天有点累”，发送后点聊天记录，应依次看到问候、自己的消息和回复。刷新后仍是这三条。不同浏览器访问同一服务会共享记录。

## Windows PowerShell 启动

安装 Node.js 24 和 Python 3.12，在项目根目录依次运行

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd ci
npm.cmd run build
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8765
```

打开 http://127.0.0.1:8765 。开发时另开一个终端执行 npm.cmd run dev，打开 Vite 显示的地址即可热更新。修改后端后重启 Python 服务。

## 跟着一条请求读代码

1. 在浏览器按 F12，打开网络面板，刷新。找到 POST /api/open，查看 day 参数。main.tsx 的 useEffect 读取电脑本地日期，让午夜的划分跟随用户。
2. 打开 backend/repository.py 的 save_greeting。两个标签页可能同时请求，两边都以为今天还没问候。SQLite 的 greeting_day 唯一约束加上冲突时跳过写入，让两个请求只产生一条问候。普通消息的日期列为空，可以保存多条。
3. 在 main.tsx 的 send 中找到 POST /api/chat。后端 service.py 的 chat 先取得回复，再在一个事务中保存双方消息。试着断开服务发送一句话，观察草稿是否保留。恢复后重试。
4. 练习修改 backend/provider.py 中 reply 的模拟回复，重启服务，验证“累”和“你好”走不同分支。用 git diff 查看变化。

## 模型与数据

默认使用固定的演示台词。接入硅基流动时，复制 backend/.env.example 为 backend/.env，填入密钥和账户可用的对话模型 ID，重启后端。此时用户新消息和最近 12 条消息会发送到硅基流动。聊天原文保存在根目录 chat.db。完整历史会返回给界面，当前规模适合个人试用。

## 迭代流程

从 main 建立短期功能分支，每次记录一条需求、验收场景、代码改动和验证结果，审查 git diff 后提交。下一课验证模型请求和失败处理。随后实现每六轮摘要、长期记忆管理和基于历史的问候。Windows 桌面封装留到 Web 功能稳定后。

## v0.4.2 问候与数据库迁移

修改首次和再次见面的文案，请看 backend/greetings.py。浏览器提供本地日期，repository.save_greeting 通过唯一约束处理同日并发。

FastAPI 启动时自动升级 SQLite。0001 接管旧表或新建空表，0002 增加 created_at。应用写入的新消息使用 UTC，旧消息时间为空。安排更新前停服，用 SQLite backup 备份 chat.db。迁移失败时事务回滚，排查后重新启动。

在 Windows 项目根目录查看版本和模型一致性：

```powershell
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

在数据库副本上用 alembic downgrade 0001 演练降级，再用 alembic upgrade head 恢复结构。降级会删除时间列，恢复原时间值需要使用备份。
