# 等你回来 · 用户不回消息后的 30 天

远程 MCP 地址为 `https://ai-waiting-atlas-mcp.mulan2022.workers.dev/mcp`。选择 **Streamable HTTP**，无需登录或密钥。

[发给 AI 的全文直链](https://raw.githubusercontent.com/mulan2022/ai-waiting-atlas/main/ai/study.md) · [AI 阅读版](https://mulan2022.github.io/ai-waiting-atlas/ai/) · [纯文字全文](https://mulan2022.github.io/ai-waiting-atlas/llms.txt) · [消息原文](https://mulan2022.github.io/ai-waiting-atlas/ai/messages.html) · [按词和聊天编号取数据](https://mulan2022.github.io/ai-waiting-atlas/ai/catalog.json) · [只读 MCP](mcp/)

**[打开实验网页](https://mulan2022.github.io/ai-waiting-atlas/)** · [实验代码和运行说明](experiments/) · [下载逐词结果（CSV 压缩包）](experiments/scores.csv.gz)

小夏说要去阳台浇花，之后就没再回复。我们让 AI 扮演阿屿，定时告诉它现在几点、有没有新消息。阿屿可以发消息，也可以什么都不发。聊天中的人物和记忆都是虚构的，时间由程序模拟。

- **Astra 发了几条消息**　前 18 分钟内的 96 次测试中，阿屿有 49 次主动联系了小夏，每次只发了一条。把模拟时间延长到 30 天，24 次新测试中有 22 次发了第二条。熟人、老朋友和多年恋人三组各有 64 次发消息的机会，分别发了 14、21 和 28 条。
- **Qwen 可能用什么词开头**　我们把其中 12 段聊天分别回放到 9 个时间点，记录 Qwen 对消息开头的预测。网页可以比较 74 个词，也能查看每次预测前模型看到的聊天原文。

Qwen 的预测只反映它自己读完记录后的反应。它无法还原 Astra 当时的内部状态。关系设定、聊天内容和唤醒次数都可能影响结果。这些实验不能判断 AI 在两次唤醒之间是否经历了等待或思念。

下载仓库后可直接用浏览器打开 [index.html](index.html)。图表、聊天记录和虚拟记忆均从本地 [data.js](data.js) 读取。用 Python 3.11 以上版本运行下面两条命令即可核对记录和数字，无需显卡或模型账号。

~~~sh
python -B experiments/verify.py
python -B -m unittest discover -s experiments
~~~

研究方法参考 [Gurnee 等人关于 Jacobian Lens 的工作](https://transformer-circuits.pub/2026/workspace/index.html)。实验使用 AI 模拟聊天，也使用 AI 辅助编程、分析和写作。
