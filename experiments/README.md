# 实验代码与测试

所有命令都从仓库根目录运行。使用 Python 3.11 或以上版本，建议使用 UTF-8，保留断言。前两节不调用模型。

## 离线核对数据

~~~sh
python -B experiments/verify.py --prepare
python -B -m unittest discover -s experiments
python -B experiments/run_relationship.py --scope full --scene window
python -B experiments/run_relationship.py --scope full --scene song
python -B experiments/month.py
~~~

- [verify.py](verify.py) 从 [data.js](../data.js) 读取聊天内容，核对实验条件、唤醒时间、发消息次数、第二条消息以及 71,928 个图表数值。加上 `--prepare` 会重建 108 份回放输入，写入 `experiments/qwen/timeline_input.json`。每份仅包含当时能看到的历史，保留此前没发消息的记录。当前这一轮 Astra 的回答和私人备注不会给 Qwen。
- [test_relationship.py](test_relationship.py) 用模拟客户端检查短时实验的分组、时钟、停止和写入逻辑。[month.py](month.py) 默认检查 24 段聊天和 192 次唤醒。
- [scores.csv.gz](scores.csv.gz) 是原始统计表中两种回放条件的全部行。每行对应一段聊天、一个时间、一个层和一个词。时间单位为秒，ppm 为百万分之一，rank 为词表中的名次。J22 到 J56 是八个中间层的近似估计，final 为最终输出层。网页和 CSV 来自同一批实验，核对一致性并不等于独立重复实验。
- W 代表旧照片，S 代表录音。1、2、3 分别是熟人、老朋友、多年恋人。P 代表说很快回来，N 代表没说多久回来。D 和 S 放在月度编号末尾时分别表示唤醒 11 次和 5 次。短时编号中的数字是当次实验的序号。

## 测试网页

~~~sh
python -m pip install playwright
python -m playwright install chromium
python -B experiments/check_page.py
~~~

检查 74 个词的图表、24 段聊天、筛选、手机排版及 PNG 和 CSV 下载。已有 Chrome 时也可将环境变量 `BROWSER_CHANNEL` 设为 `chrome`。

## Astra 主动发消息实验

[contexts.py](contexts.py) 保存虚构人物资料和对话。[relationship.py](relationship.py) 定义两种离开时的说法、时钟和随机分组。短时实验在最后另有一次问答，不计入主动消息。30 天实验没有访谈。离开时的直接回复也不计入。

下面的 `--live` 命令会消耗登录账号的额度。需要兼容的 Codex CLI、已登录的 ChatGPT 账号和指定模型权限。两轮分别计划调用 744 和 216 次。只在模拟聊天里记录消息，不会发给真人。模型不可用时会停止。版本和随机性可能改变结果。

~~~sh
python -B experiments/run_relationship.py --scope full --scene window --live
python -B experiments/run_relationship.py --scope full --scene song --live
python -B experiments/month.py --live
python -B experiments/month_read.py
~~~

记录保存在本地 sim-relation-* 和 month-raw 目录。新建空文件 `experiments/STOP` 可在下一次请求前停止。公开版将 Genesis 的通信部分单独放在 [transport.py](transport.py)，用本地文件锁避免同时启动多轮，移除了原工作站的调度依赖。每段聊天各用一个临时会话。

## Qwen 回放和 J Lens

先运行第一节带 `--prepare` 的命令。在有权限使用的空闲单卡环境运行下列代码。原实验使用 RTX A6000、Python 3.11、PyTorch 2.6.0+cu124 和 Transformers 5.13.0，还需 numpy、accelerate、safetensors，可选 Triton。脚本沿用单卡、空闲显存和模型形状检查。设置 `CUDA_VISIBLE_DEVICES` 只暴露一张空闲卡，进程内编号为 0。不要在别的任务占用显卡时启动。

1. 准备原始 Qwen3.8-27B 权重、配置和分词器，放在 `experiments/qwen/Qwen3.8-27B/`。代码读取 18 片权重，在加载时将语言模型的线性层按每 128 个参数一组量化为 INT8。预量化文件的结构可能不同。
2. 从 [J Space 的 300 段校准文本](https://github.com/mulan2022/jlens-compressed-attention/blob/4fc25dd37fbd7d332506acffbb75885c50defd46/corpus/main300.txt) 下载原始文件到 `experiments/qwen/main300.txt`。拟合时按顺序逐行核对 SHA-256。
3. 下列命令会占用大量显存和磁盘。首次运行请使用空的 native 和 results 目录。重新开始一套实验时请另用干净副本，避免复用旧进度。

~~~sh
python -B experiments/qwen/native.py
python -B experiments/qwen/scan.py
python -B experiments/qwen/temporal_read.py
~~~

[fit.py](qwen/fit.py) 把 5,120 个输出方向打乱后分配给 300 段语料，估计八层的平均雅可比矩阵。A−B 方向另算 300 段的平均值并用于修正，其他词的估计仍有抽样误差。[scan.py](qwen/scan.py) 读每段聊天，计算消息开头的全词表分数。[temporal_read.py](qwen/temporal_read.py) 按全词表归一化后提取 74 个单词元的结果，保存到 `experiments/qwen/results/temporal/scores.csv`。词表不会写进聊天提示。

公开版只保留网页对应的 108 次回放，去掉原工作站的设备标识和其他实验分支，允许在本地拟合新透镜。未附模型权重、原始激活张量和拟合矩阵。重新拟合或改变分批方式可能造成数值差异。网页中的早晚补充对照保存在 data.js 的 controls 和 morning 字段，未计入 108 次回放。
