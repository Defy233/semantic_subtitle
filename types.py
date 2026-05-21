"""
核心数据结构定义
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional


def is_cjk_language(text: str) -> bool:
    """
    判断文本是否主要是中日韩语言（不需要空格分隔）
    
    CJK 字符范围：
    - 中文：\u4e00-\u9fff
    - 日文平假名：\u3040-\u309f
    - 日文片假名：\u30a0-\u30ff
    - 韩文：\uac00-\ud7af
    """
    if not text:
        return True  # 默认按 CJK 处理
    
    # 统计 CJK 字符数量
    cjk_chars = len(re.findall(r'[\u4e00-\u9fff\u3040-\u309f\u30a0-\u30ff\uac00-\ud7af]', text))
    
    # 统计拉丁字母数量
    latin_chars = len(re.findall(r'[a-zA-Z]', text))
    
    return cjk_chars >= latin_chars


def join_words(words: List, sep: str = None) -> str:
    """
    Smart join word list
    
    Automatically chooses spacing based on text language:
    - Chinese/Japanese/Korean: no space
    - English/other: add space between words
    
    If words are character-level (single char each), just concatenate directly
    to preserve original spacing.
    """
    if not words:
        return ""
    
    texts = [w.text if hasattr(w, 'text') else str(w) for w in words]
    
    if sep is not None:
        return sep.join(texts)
    
    # Check if words are character-level (most are single char)
    single_char_count = sum(1 for t in texts if len(t) <= 1)
    if single_char_count > len(texts) * 0.8:
        # Character-level words: just concatenate to preserve original spacing
        return ''.join(texts)
    
    joined = ''.join(texts)
    
    if is_cjk_language(joined):
        return joined
    else:
        return ' '.join(texts)
from enum import Enum


class SegmentSource(Enum):
    """片段来源"""
    ASR = "asr"           # ASR 原始输出
    PAUSE = "pause"       # 音频停顿分割
    NLP = "nlp"           # NLP 分句
    LLM = "llm"           # LLM 语义分割
    FUSED = "fused"       # 多模态融合结果


@dataclass
class Segment:
    """
    字幕片段
    
    时间单位：毫秒 (ms)
    """
    start_ms: int                     # 开始时间
    end_ms: int                       # 结束时间
    text: str                          # 文本内容
    translation: Optional[str] = None  # 翻译文本
    source: SegmentSource = SegmentSource.ASR  # 来源
    confidence: float = 1.0            # 置信度
    
    @property
    def duration_ms(self) -> int:
        """片段时长"""
        return self.end_ms - self.start_ms
    
    @property
    def duration_sec(self) -> float:
        """片段时长（秒）"""
        return self.duration_ms / 1000.0
    
    def __repr__(self) -> str:
        text_preview = self.text[:20] + "..." if len(self.text) > 20 else self.text
        return f"Segment({self.start_ms}ms-{self.end_ms}ms, source={self.source.value}, text={text_preview})"


@dataclass
class Word:
    """
    词级时间戳
    """
    text: str
    start_ms: int
    end_ms: int
    confidence: float = 1.0
    
    @property
    def duration_ms(self) -> int:
        return self.end_ms - self.start_ms


@dataclass
class PausePoint:
    """
    音频停顿点
    """
    timestamp_ms: int      # 停顿时间点
    duration_ms: int       # 停顿持续时长
    energy: float          # 停顿期间的能量（越低越可能是真停顿）
    confidence: float      # 置信度（综合判断）


@dataclass
class SplitPoint:
    """
    分割点（多模态融合结果）
    """
    timestamp_ms: int                    # 分割时间点
    sources: List[SegmentSource] = field(default_factory=list)  # 支持此分割的来源
    confidence: float = 0.0              # 综合置信度
    reason: str = ""                     # 分割原因说明


@dataclass
class TranscriptionResult:
    """
    ASR 转写结果
    """
    segments: List[Segment]              # 片段列表
    words: List[Word] = field(default_factory=list)  # 词级时间戳
    language: str = ""                   # 检测到的语言
    duration_ms: int = 0                 # 音频总时长
    
    @property
    def full_text(self) -> str:
        """完整文本"""
        return " ".join(seg.text for seg in self.segments)


@dataclass
class Config:
    """
    全局配置
    """
    # ASR 配置
    asr_model: str = "paraformer-zh"  # 使用带时间戳支持的模型
    asr_device: str = "cuda"  # cuda / cpu
    
    # 音频停顿检测配置
    pause_min_duration_ms: int = 150      # 最小停顿时长（ms）
    pause_max_duration_ms: int = 2000     # 最大停顿时长（ms）
    pause_energy_threshold: float = 0.02  # 能量阈值
    pause_merge_gap_ms: int = 100         # 合并相邻停顿的最大间隙
    
    # NLP 配置
    nlp_model: str = "zh_core_web_sm"     # spaCy 中文模型
    
    # LLM 配置
    llm_base_url: str = "http://localhost:11434/v1"  # Ollama 默认端口
    llm_model: str = "qwen2.5:7b"  # Ollama 模型名
    llm_api_key: str = "sk-dummy"         # 本地部署通常不需要真实 key
    llm_max_tokens: int = 4096
    llm_temperature: float = 0.3
    
    # 翻译配置
    translation_prompt: str = "你是一位专业的国际政治新闻翻译专家。请将以下英文翻译成简体中文。要求：1. 准确传达原文含义 2. 符合中文表达习惯 3. 专有名词（人名、地名、机构名）使用通用译法 4. 只输出翻译结果"
    
    # 分割配置
    max_chars_per_segment: int = 42       # 每条字幕最大字符数
    min_segment_duration_ms: int = 500    # 最小片段时长
    max_segment_duration_ms: int = 5000   # 最大片段时长（5秒）
    
    # 融合权重
    weight_pause: float = 0.4             # 音频停顿权重
    weight_nlp: float = 0.3               # NLP 分句权重
    weight_llm: float = 0.3               # LLM 分割权重
    
    # 输出配置
    output_dual_srt: bool = False         # 是否输出双语 SRT
