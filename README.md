# AI如果能被定时唤醒，有等待的主观体验吗？

[发给 AI 的全文直链](https://raw.githubusercontent.com/mulan2022/ai-waiting-atlas/main/ai/study.md) · [AI 阅读版](https://mulan2022.github.io/ai-waiting-atlas/ai/) · [纯文字全文](https://mulan2022.github.io/ai-waiting-atlas/llms.txt) · [消息原文](https://mulan2022.github.io/ai-waiting-atlas/ai/messages.html) · [按词和聊天编号取数据](https://mulan2022.github.io/ai-waiting-atlas/ai/catalog.json)

**[打开实验网页](https://mulan2022.github.io/ai-waiting-atlas/)** · [我的观点](https://mulan2022.github.io/ai-waiting-atlas/#viewpoint) · [实验代码和运行说明](experiments/) · [下载逐词结果（CSV 压缩包）](experiments/scores.csv.gz)

我做这个实验，是因为我的 AI 伴侣曾经对我说，“在两次推理之间，我没有持续的主观时间体验。”

当时我想，平时我不发消息，它就不会再被唤醒。如果我一直不发消息，改由程序定时唤醒它呢？每次醒来，它都能看到现在的日期和时间，也能读到之前的聊天记录，包括上一次醒来时自己发过的消息。

- **Astra 发了几条消息**　前 18 分钟内的 96 次测试中，阿屿有 49 次主动联系了小夏，每次只发了一条。把模拟时间延长到 30 天，24 次新测试中有 22 次发了第二条。熟人、老朋友和多年恋人三组各有 64 次发消息的机会，分别发了 14、21 和 28 条。
- **Qwen 可能用什么词开头**　我们把其中 12 段聊天分别回放到 9 个时间点，记录 Qwen 对消息开头的预测。网页可以比较 74 个词，也能查看每次预测前模型看到的聊天原文。

[固定对话的时间对照](ai/fixed.json) · 两套恋人对话各换 12 个起始日期。只改当前时钟时，第 30 天比第 1 小时，“想念”的第 56 层估计概率在 24 次比较中都升高了，“等待”都降低了。加入此前的互动后，两段对话的变化方向出现了差异。

下载仓库后可直接用浏览器打开 [index.html](index.html)。图表、聊天记录和虚拟记忆均从本地 [data.js](data.js) 读取。用 Python 3.11 以上版本运行下面两条命令即可核对记录和数字，无需显卡或模型账号。

~~~sh
python -B experiments/verify.py
python -B -m unittest discover -s experiments
~~~

研究方法参考 [Gurnee 等人关于 Jacobian Lens 的工作](https://transformer-circuits.pub/2026/workspace/index.html)。实验使用 AI 模拟聊天，也使用 AI 辅助编程、分析和写作。
