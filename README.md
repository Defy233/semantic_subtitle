# Semantic Subtitle - 多模态语义分割字幕生成工具

给定音频文件，按照语义打上时间戳，按需做翻译，和输入的音频对齐时长后，输出字幕文件。

## 功能特性

- **多模态语义分割**：融合音频停顿、NLP 分句、LLM 语义理解三种信号，智能确定句子边界
- **高质量 ASR**：基于 FunASR Paraformer 模型，中文语音识别效果优秀，支持词级时间戳
- **可选翻译**：支持本地 Qwen 模型批量翻译，每 20 条一批并携带上下文
- **时长对齐**：自动对齐字幕时间轴到音频总长，支持智能分配和比例拉伸两种模式
- **多格式导出**：支持 SRT、VTT、TXT 格式，支持双语字幕输出
- **灵活配置**：所有参数均可通过命令行或 Python API 调整，支持禁用特定分割方法

## 系统要求

| 组件 | 最低要求 | 推荐配置 |
|------|---------|---------|
| Python | 3.10 | 3.10 - 3.11 |
| CUDA | 可选 | 11.7+（GPU 加速 ASR） |
| 内存 | 8 GB | 16 GB+ |
| 磁盘 | 5 GB（模型文件） | SSD |
| Ollama | 可选（翻译/LLM 分割） | 最新版 |

## 安装步骤

### 1. 克隆项目

```bash
git clone <repo-url>
cd buzz-main/semantic_subtitle
```

### 2. 安装 Python 依赖

```bash
pip install -e .
```

### 3. 下载 spaCy 中文模型（NLP 分句需要）

```bash
python -m spacy download zh_core_web_sm
```

### 4. 安装 Ollama 并拉取模型（翻译和 LLM 分割需要）

```bash
# 安装 Ollama: https://ollama.ai
# 拉取模型
ollama pull qwen2.5:7b
```

### 依赖说明

| 依赖 | 用途 | 必须 |
|------|------|------|
| FunASR | ASR 语音识别（Paraformer 模型） | 是 |
| spaCy | NLP 句子边界检测 | 是 |
| OpenAI SDK | 调用本地 LLM（兼容 Ollama API） | 翻译时必须 |
| librosa | 音频时长获取 | 是 |
| PyAV | 音频/视频处理（备选） | 否 |
| tqdm | 进度条显示 | 否 |

## 快速开始

### 命令行

```bash
# 基本用法 - 生成 SRT 字幕
python -m semantic_subtitle.cli audio.mp3

# 带翻译
python -m semantic_subtitle.cli audio.mp3 --translate --target-lang 英文

# 指定输出路径和格式
python -m semantic_subtitle.cli audio.mp3 -o output.srt --format srt

# 输出双语字幕（原文 + 翻译）
python -m semantic_subtitle.cli audio.mp3 --translate --dual

# 自定义 LLM 地址和模型
python -m semantic_subtitle.cli audio.mp3 \
    --llm-url http://localhost:8000/v1 \
    --llm-model Qwen2.5-7B-Instruct

# 禁用某些分割方法
python -m semantic_subtitle.cli audio.mp3 --no-pause --no-llm

# 调整每条字幕最大字符数
python -m semantic_subtitle.cli audio.mp3 --max-chars 36

# 详细日志输出
python -m semantic_subtitle.cli audio.mp3 -v
```

### GUI 图形界面

```bash
python -m semantic_subtitle.gui
```

拖拽音频文件到窗口，一键生成字幕。适合不熟悉命令行的用户。

### 快捷启动（Windows）

双击项目根目录下的 `启动字幕工具.bat` 文件，即可启动 GUI。

### Python API

```python
from semantic_subtitle import create_processor

# 创建处理器
processor = create_processor(
    llm_base_url="http://localhost:11434/v1",
    llm_model="qwen2.5:7b",
    asr_device="cuda"
)

# 处理单个音频文件
segments = processor.process(
    audio_path="audio.mp3",
    output_path="output.srt",
    translate=True,
    target_lang="英文",
    use_pause=True,   # 音频停顿检测
    use_nlp=True,     # NLP 分句
    use_llm=True,     # LLM 语义分割
    dual_language=True
)

# 查看结果
for seg in segments:
    print(f"{seg.start_ms}ms - {seg.end_ms}ms: {seg.text}")
    if seg.translation:
        print(f"  翻译: {seg.translation}")

# 批量处理
results = processor.process_batch(
    audio_paths=["audio1.mp3", "audio2.mp3", "audio3.mp3"],
    output_dir="./output",
    translate=True,
    target_lang="英文"
)
```

## 项目架构

### 处理流程

```
音频输入 → [ASR 语音识别] → [多模态融合分割] → [翻译(可选)] → [时长对齐] → 字幕导出
                                |
                    ┌───────────┼───────────┐
                    |           |           |
                音频停顿检测   NLP 分句    LLM 语义分割
                    |           |           |
                    └───────────┴───────────┘
                                |
                        500ms 容差窗口聚类
                                |
                        加权融合 + 后处理
```

### 核心模块说明

| 模块 | 文件 | 功能 | 输入 | 输出 |
|------|------|------|------|------|
| ASR 语音识别 | `asr.py` | 使用 FunASR Paraformer 进行语音识别 | 音频文件 | `TranscriptionResult` |
| 停顿检测 | `pause_detector.py` | 分析音频能量曲线，检测静音段 | 音频文件 | `List[PausePoint]` |
| NLP 分句 | `nlp_splitter.py` | 使用 spaCy 进行语法分句 | 文本/词列表 | 句子分组 |
| LLM 分割 | `llm_splitter.py` | 使用 LLM 理解语义进行分割 | 文本/词列表 | 句子分组 |
| 多模态融合 | `fusion.py` | 融合三种分割信号，生成最终分割点 | 所有信号 | `List[Segment]` |
| 翻译 | `llm_splitter.py` | 批量翻译字幕文本 | `List[Segment]` | 带翻译的 `Segment` |
| 导出 | `exporter.py` | 时长对齐 + 去重叠 + 格式化输出 | `List[Segment]` | SRT/VTT/TXT 文件 |
| 管道 | `pipeline.py` | 整合所有模块的完整处理流程 | 音频文件 | 字幕文件 |
| 命令行 | `cli.py` | argparse 命令行接口 | 命令行参数 | 字幕文件 |
| GUI | `gui.py` | 图形界面 | 拖拽文件 | 字幕文件 |

### 数据流详解

**Step 1: ASR 语音识别 (FunASR Paraformer)**

输入音频文件，输出 `TranscriptionResult`，包含：
- `segments`: 句子级片段列表
- `words`: 词级时间戳列表
- `duration_ms`: 音频总时长

**Step 2: 多模态融合分割 (fusion.py)**

1. 并行收集三种分割信号：
   - **音频停顿检测**：分析能量曲线，检测低能量区域
   - **NLP 分句**：基于标点和语法结构进行句子边界检测
   - **LLM 语义分割**：使用 Qwen 理解语义，处理无标点情况
2. 500ms 容差窗口聚类融合：时间相近的候选点合并
3. 加权置信度计算：多来源支持的分割点置信度更高
4. 后处理：合并短片段（< 500ms）+ 拆分长片段（> 42 字符或 > 5000ms）

**Step 3: 翻译 (可选, LLMTranslator)**

- 每 20 条一批，携带上下文批量翻译
- 使用 Qwen 模型，支持多语言

**Step 4: 导出 (exporter.py)**

- 时长对齐：智能分配剩余时间到最后几条字幕
- 去重叠：确保相邻字幕之间至少 50ms 间隙
- 格式化输出：SRT / VTT / TXT

## 配置参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `asr_model` | `paraformer-zh` | ASR 模型名称 |
| `asr_device` | `cuda` | ASR 运行设备 (cuda / cpu) |
| `llm_base_url` | `http://localhost:11434/v1` | LLM API 地址（Ollama 默认端口） |
| `llm_model` | `qwen2.5:7b` | LLM 模型名称 |
| `llm_api_key` | `sk-dummy` | LLM API Key（本地部署通常不需要真实 key） |
| `llm_temperature` | `0.3` | LLM 生成温度 |
| `max_chars_per_segment` | `42` | 每条字幕最大字符数 |
| `min_segment_duration_ms` | `500` | 最小片段时长（毫秒） |
| `max_segment_duration_ms` | `5000` | 最大片段时长（毫秒） |
| `weight_pause` | `0.4` | 音频停顿信号权重 |
| `weight_nlp` | `0.3` | NLP 分句信号权重 |
| `weight_llm` | `0.3` | LLM 语义分割权重 |
| `pause_min_duration_ms` | `150` | 最小停顿时长（毫秒） |
| `pause_max_duration_ms` | `2000` | 最大停顿时长（毫秒） |
| `pause_energy_threshold` | `0.02` | 停顿检测能量阈值 |
| `nlp_model` | `zh_core_web_sm` | spaCy NLP 模型 |

> **提示**：三个分割权重（weight_pause + weight_nlp + weight_llm）之和应为 1.0。音频停顿信号通常权重最高，因为它直接反映说话节奏。

## 常见问题

### Q: ASR 识别效果不好怎么办？

- 确保音频质量清晰，采样率不低于 16kHz
- 尝试使用 `--asr-device cuda` 启用 GPU 加速
- 对于英文音频，可以使用 `--use-whisper` 切换到 faster-whisper 模型

### Q: LLM 分割或翻译报错？

- 确认 Ollama 已安装并运行：`ollama serve`
- 确认模型已拉取：`ollama list`
- 检查 API 地址是否正确，默认为 `http://localhost:11434/v1`
- 可以通过 `--no-llm` 禁用 LLM 分割，仅使用停顿检测和 NLP 分句

### Q: 字幕时间轴不准确？

- 检查音频文件是否完整
- 尝试调整 `--max-chars` 参数（默认 42）
- 可以通过 `--no-pause` 或 `--no-nlp` 排查是哪种分割信号导致的问题

### Q: 如何调整分割粒度？

- 减小 `--max-chars` 值可以获得更短的字幕（如 `--max-chars 30`）
- 增大 `--max-chars` 值可以获得更长的字幕（如 `--max-chars 56`）
- 调整权重比例可以改变不同信号的影响程度

### Q: 支持哪些音频格式？

- 支持 mp3、wav、m4a、flac 等常见音频格式
- 也支持 mp4、mkv 等视频文件（会自动提取音频轨道）

### Q: 如何在没有 GPU 的机器上运行？

- 使用 `--asr-device cpu` 切换到 CPU 模式
- CPU 模式下 ASR 速度较慢，建议使用较短的音频文件

## 示例输出

```
============================================================
语义字幕生成器
============================================================
输入: audio.mp3

[1/4] ASR 语音识别...
      检测到 45 个片段
      音频时长: 60.00s

[2/4] 多模态语义分割...
      音频停顿: 启用
      NLP 分句: 启用
      LLM 分割: 启用
      分割后: 23 个片段

[3/4] 翻译 (英文)...
      已翻译: 23/23 条

[4/4] 导出字幕...

============================================================
完成! 输出: audio.srt
============================================================

生成字幕摘要:
  片段数: 23
  总字符: 486
  平均时长: 2609ms
  已翻译: 23/23
```

## License

MIT
