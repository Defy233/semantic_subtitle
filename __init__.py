"""
Semantic Subtitle - 多模态语义分割字幕生成工具

核心功能：
1. ASR 语音识别 (FunASR Paraformer)
2. 多模态语义分割 (音频停顿 + NLP + LLM 融合)
3. 可选翻译 (本地 Qwen)
4. 时长对齐 + SRT 导出
"""

__version__ = "0.1.0"
