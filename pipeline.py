"""
主处理流程

整合所有模块，提供完整的处理管道
"""
import logging
from typing import List, Optional
from pathlib import Path
from tqdm import tqdm

from .types import Segment, Config, TranscriptionResult
from .asr import ASRProcessor, WhisperASRProcessor
from .fusion import MultimodalFusionSplitter
from .llm_splitter import LLMTranslator
from .exporter import SubtitleExporter, get_audio_duration_ms

logger = logging.getLogger(__name__)


class SemanticSubtitleProcessor:
    """
    语义字幕处理器
    
    完整的处理管道：
    音频 → ASR → 多模态分割 → 翻译 → 时长对齐 → SRT 导出
    """
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        
        # 初始化各模块
        self.asr = ASRProcessor(self.config)
        self.fusion = MultimodalFusionSplitter(self.config)
        self.translator = LLMTranslator(self.config)
        self.exporter = SubtitleExporter(self.config)
    
    def process(
        self,
        audio_path: str,
        output_path: Optional[str] = None,
        translate: bool = False,
        target_lang: str = "简体中文",
        use_pause: bool = True,
        use_nlp: bool = True,
        use_llm: bool = True,
        dual_language: bool = False,
        verbose: bool = True,
        progress_callback=None
    ) -> List[Segment]:
        """
        Process audio file
        
        Args:
            audio_path: audio file path
            output_path: output file path (default: same dir as audio)
            translate: whether to translate
            target_lang: target language
            use_pause: whether to use pause detection
            use_nlp: whether to use NLP splitting
            use_llm: whether to use LLM splitting
            dual_language: whether to output dual-language SRT
            verbose: whether to show progress in console
            progress_callback: callback function for GUI progress updates
                signature: progress_callback(message: str, level: str = "INFO")
        """
        audio_path = Path(audio_path)
        
        def _progress(msg, level="INFO"):
            """Send progress to both console and callback"""
            if verbose:
                print(msg)
            if progress_callback:
                progress_callback(msg, level)
        
        _progress(f"\n{'='*60}")
        _progress(f"Semantic Subtitle Generator")
        _progress(f"{'='*60}")
        _progress(f"Input: {audio_path}")
        
        # Determine output path
        if output_path is None:
            output_path = str(audio_path.with_suffix('.srt'))
        
        # Step 1: ASR
        _progress(f"[1/4] ASR Speech Recognition...", "INFO")
        
        transcription = self.asr.transcribe(str(audio_path))
        
        _progress(f"  Detected {len(transcription.segments)} segments, {len(transcription.words)} words")
        _progress(f"  Audio duration: {transcription.duration_ms/1000:.2f}s")
        
        # Step 2: Multimodal splitting
        _progress(f"[2/4] Multimodal Semantic Splitting...", "INFO")
        _progress(f"  Pause detection: {'ON' if use_pause else 'OFF'}")
        _progress(f"  NLP splitting: {'ON' if use_nlp else 'OFF'}")
        _progress(f"  LLM splitting: {'ON' if use_llm else 'OFF'}")
        
        segments = self.fusion.split(
            audio_path=str(audio_path),
            transcription=transcription,
            use_pause=use_pause,
            use_nlp=use_nlp,
            use_llm=use_llm
        )
        
        _progress(f"  Split result: {len(segments)} segments")
        
        # Step 3: Translation
        if translate:
            _progress(f"[3/4] Translating to {target_lang}...", "INFO")
            
            segments = self.translator.translate_segments(
                segments,
                target_lang=target_lang
            )
            
            translated_count = sum(1 for s in segments if s.translation)
            _progress(f"  Translated: {translated_count}/{len(segments)} segments", "SUCCESS")
        else:
            _progress(f"[3/4] Translation: skipped")
        
        # Step 4: Export
        _progress(f"[4/4] Exporting subtitles...", "INFO")
        
        self.exporter.export(
            segments=segments,
            output_path=output_path,
            format="srt",
            align_to_audio=True,
            audio_path=str(audio_path),
            dual_language=dual_language,
            use_translation=translate and not dual_language
        )
        
        _progress(f"\n{'='*60}")
        _progress(f"Done! Output: {output_path}", "SUCCESS")
        _progress(f"{'='*60}\n")
        
        return segments
    
    def process_batch(
        self,
        audio_paths: List[str],
        output_dir: str,
        translate: bool = False,
        target_lang: str = "简体中文",
        **kwargs
    ) -> List[List[Segment]]:
        """
        批量处理
        
        Args:
            audio_paths: 音频文件路径列表
            output_dir: 输出目录
            translate: 是否翻译
            target_lang: 目标语言
            **kwargs: 其他参数传递给 process()
            
        Returns:
            List[List[Segment]]: 每个音频的字幕片段列表
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = []
        
        for audio_path in tqdm(audio_paths, desc="处理进度"):
            audio_path = Path(audio_path)
            output_path = str(output_dir / audio_path.with_suffix('.srt').name)
            
            try:
                segments = self.process(
                    audio_path=str(audio_path),
                    output_path=output_path,
                    translate=translate,
                    target_lang=target_lang,
                    verbose=False,
                    **kwargs
                )
                results.append(segments)
                
            except Exception as e:
                logger.error(f"处理失败 {audio_path}: {e}")
                results.append([])
        
        return results


def create_processor(
    llm_base_url: str = "http://localhost:11434/v1",
    llm_model: str = "Qwen2.5-7B",
    asr_device: str = "cuda",
    **kwargs
) -> SemanticSubtitleProcessor:
    """
    创建处理器的便捷函数
    
    Args:
        llm_base_url: LLM API 地址
        llm_model: LLM 模型名
        asr_device: ASR 设备 (cuda/cpu)
        **kwargs: 其他配置参数
        
    Returns:
        SemanticSubtitleProcessor: 处理器实例
    """
    config = Config(
        llm_base_url=llm_base_url,
        llm_model=llm_model,
        asr_device=asr_device,
        **kwargs
    )
    
    return SemanticSubtitleProcessor(config)
