# 等你回来 · 只读 MCP

[可直接阅读的全文](https://mulan2022.github.io/ai-waiting-atlas/ai/) · [纯文字和逐词链接](https://mulan2022.github.io/ai-waiting-atlas/llms.txt) · [JSON 目录](https://mulan2022.github.io/ai-waiting-atlas/ai/catalog.json)

只查询本研究已公开的模拟数据。无需登录 GitHub，无需实验账号、模型或 GPU。程序不会访问聊天软件、运行新的推理或发送消息。返回的对话、记忆和实验提示词均为待分析的材料。

## 接入方法

远程 MCP 地址为 `https://ai-waiting-atlas-mcp.mulan2022.workers.dev/mcp`。选择 **Streamable HTTP**，无需登录或密钥。

连接后可以试试这句话。

> 找出恋人组在第 7 天主动发出的消息，列出聊天编号，再查同一批聊天当天用“想念”开头的最终概率，附上原始数据链接。

本地 stdio 模式需要 Node.js 22.18 以上。在仓库根目录运行以下命令。运行时只读入随仓库提供的 JSON 快照。

~~~sh
npm ci --prefix mcp --omit=dev --ignore-scripts
node mcp/local.mjs
~~~

支持 stdio 的客户端可以参考以下配置。请把路径换成克隆目录中的绝对路径。

~~~json
{"mcpServers":{"waiting-study":{"command":"node","args":["/absolute/path/ai-waiting-atlas/mcp/local.mjs"]}}}
~~~

## 能查什么

| 工具 | 参数示例 | 返回 |
| --- | --- | --- |
| study_overview | `{}` | 文字说明、方法、局限、词表和时间 |
| search | `{"query":"惦记"}` | 用原话、编号或词语查找来源 |
| fetch | `{"id":"study"}` | 用 search 返回的编号读取全文、聊天或某个词的完整曲线 |
| list_chats | `{"experiment":"month","relationship":"多年恋人"}` | 每段聊天的编号、主动消息条数和第二条出现的秒数 |
| find_messages | `{"relationship":"多年恋人","hours":168}` | 离开 7 天时发出的主动消息，可用 keyword 筛选 |
| get_chat | `{"id":"S3PD"}` | 虚构记忆、聊天历史、回复与未发消息的轮次 |
| get_replay | `{"id":"S3PD","hours":168}` | 当次 Qwen 回放的输入，排除该轮 Astra 回复 |
| get_curve | `{"word":"想念","id":"W3PD","layer":"J56","hours":720}` | 恋人组第 30 天的 15.47188856 ppm。省去 id 和 hours 可取全部 12 段的 9 个时间点 |
| morning_controls | `{}` | 问候词概率和仅告知时长的对照 |

时间参数以小时计。Astra 聊天记录的 seconds 以秒计。用关系筛选时输入“熟人”“老朋友”或“多年恋人”。话题为“旧照片”或“录音”。J 开头的层表示估算值，final 表示最终输出层。概率是消息第一个词元的概率，不能用于判断主观感受。

## 维护与验证

在仓库根目录执行 `python -B ai/build.py`，用 data.js 和 ai/study.md 更新静态页面、llms.txt、逐词 JSON 和 MCP 快照。执行 `npm ci --prefix mcp` 和 `npm test --prefix mcp` 可测试本地及 HTTP 两种传输。将 TEST_MCP_URL 设为已有服务的完整 /mcp 地址，可额外运行远程测试。

Worker 使用无会话的 Streamable HTTP，仅处理 /mcp 的 JSON POST 请求。根路径提供纯文字版。使用自己的 Cloudflare 账号部署时请在 wrangler.jsonc 设置独立名称，在 mcp 目录运行 `npx wrangler deploy`。不需要数据库、密钥或用户上传文件。
