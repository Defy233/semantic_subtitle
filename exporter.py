"""
时长对齐和 SRT 导出模块
"""
import logging
from typing import List, Optional
from datetime import timedelta
from pathlib import Path

from .types import Segment, Config

logger = logging.getLogger(__name__)


def get_audio_duration_ms(audio_path: str) -> int:
    """获取音频/视频时长（毫秒）"""
    try:
        import librosa
        duration_sec = librosa.get_duration(path=audio_path)
        return int(duration_sec * 1000)
    except Exception as e:
        logger.warning(f"librosa 获取时长失败: {e}")
    
    # 备选：使用 PyAV
    try:
        import av
        with av.open(audio_path) as container:
            duration = 0
            for stream in container.streams:
                if stream.duration:
                    d = float(stream.duration * stream.time_base)
                    duration = max(duration, d)
            return int(duration * 1000)
    except Exception as e:
        logger.warning(f"PyAV 获取时长失败: {e}")
    
    return 0


def align_to_duration(
    segments: List[Segment],
    target_duration_ms: int,
    mode: str = "smart"
) -> List[Segment]:
    """
    将字幕时间轴对齐到目标时长
    
    Args:
        segments: 字幕片段列表
        target_duration_ms: 目标时长（毫秒）
        mode: 对齐模式
            - "extend": 最后一条字幕延伸到目标时长
            - "smart": 智能分配剩余时间到最后几条字幕
            - "proportional": 按比例拉伸所有字幕
    
    Returns:
        List[Segment]: 对齐后的字幕片段
    """
    if not segments or target_duration_ms <= 0:
        return segments
    
    last_end = segments[-1].end_ms
    gap = target_duration_ms - last_end
    
    if gap <= 0:
        logger.debug("无需对齐，字幕已覆盖或超出音频时长")
        return segments
    
    logger.info(f"对齐时长: 当前结束={last_end}ms, 目标={target_duration_ms}ms, 差距={gap}ms")
    
    # 创建副本
    result = [
        Segment(
            start_ms=s.start_ms,
            end_ms=s.end_ms,
            text=s.text,
            translation=s.translation,
            source=s.source
        )
        for s in segments
    ]
    
    if mode == "extend":
        # 直接延伸最后一条
        result[-1].end_ms = target_duration_ms
        logger.debug(f"延伸最后一条字幕到 {target_duration_ms}ms")
    
    elif mode == "smart":
        # 智能分配到最后 N 条字幕
        n = min(3, len(result))
        extra_per_seg = gap // n
        
        for i in range(len(result) - n, len(result)):
            result[i].end_ms += extra_per_seg
        
        # 余数加到最后一条
        result[-1].end_ms += gap % n
        
        logger.debug(f"智能分配: 最后 {n} 条字幕各延长 {extra_per_seg}ms")
    
    elif mode == "proportional":
        # 按比例拉伸
        ratio = target_duration_ms / last_end
        
        for seg in result:
            seg.start_ms = int(seg.start_ms * ratio)
            seg.end_ms = int(seg.end_ms * ratio)
        
        logger.debug(f"比例拉伸: ratio={ratio:.4f}")
    
    return result


def ensure_no_overlap(
    segments: List[Segment],
    min_gap_ms: int = 50
) -> List[Segment]:
    """
    确保字幕之间没有重叠
    
    Args:
        segments: 字幕片段列表
        min_gap_ms: 最小间隙（毫秒）
    
    Returns:
        List[Segment]: 无重叠的字幕片段
    """
    if len(segments) < 2:
        return segments
    
    result = [segments[0]]
    
    for i in range(1, len(segments)):
        prev = result[-1]
        curr = segments[i]
        
        # 确保当前开始时间 >= 上一条结束时间 + 最小间隙
        new_start = max(curr.start_ms, prev.end_ms + min_gap_ms)
        
        # 如果开始时间超过了结束时间，调整结束时间
        new_end = max(curr.end_ms, new_start + 100)
        
        result.append(Segment(
            start_ms=new_start,
            end_ms=new_end,
            text=curr.text,
            translation=curr.translation,
            source=curr.source
        ))
    
    return result


def to_srt_timestamp(ms: int) -> str:
    """
    将毫秒转换为 SRT 时间戳格式
    
    格式: HH:MM:SS,mmm
    """
    hours = ms // 3600000
    ms %= 3600000
    minutes = ms // 60000
    ms %= 60000
    seconds = ms // 1000
    milliseconds = ms % 1000
    
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"


def to_vtt_timestamp(ms: int) -> str:
    """
    将毫秒转换为 VTT 时间戳格式
    
    格式: HH:MM:SS.mmm
    """
    hours = ms // 3600000
    ms %= 3600000
    minutes = ms // 60000
    ms %= 60000
    seconds = ms // 1000
    milliseconds = ms % 1000
    
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"


def save_srt(
    segments: List[Segment],
    output_path: str,
    use_translation: bool = False
):
    """
    保存为 SRT 格式
    
    Args:
        segments: 字幕片段列表
        output_path: 输出文件路径
        use_translation: 是否使用翻译文本
    """
    with open(output_path, 'w', encoding='utf-8-sig') as f:
        for i, seg in enumerate(segments):
            text = seg.translation if (use_translation and seg.translation) else seg.text
            
            if not text.strip():
                continue
            
            f.write(f"{i + 1}\n")
            f.write(f"{to_srt_timestamp(seg.start_ms)} --> {to_srt_timestamp(seg.end_ms)}\n")
            f.write(f"{text.strip()}\n")
            f.write("\n")
    
    logger.info(f"SRT 已保存: {output_path}")


def save_dual_srt(
    segments: List[Segment],
    output_path: str
):
    """
    保存为双语 SRT 格式
    
    格式：
    1
    00:00:00,000 --> 00:00:03,000
    原文
    翻译
    
    Args:
        segments: 字幕片段列表
        output_path: 输出文件路径
    """
    with open(output_path, 'w', encoding='utf-8-sig') as f:
        for i, seg in enumerate(segments):
            if not seg.text.strip():
                continue
            
            f.write(f"{i + 1}\n")
            f.write(f"{to_srt_timestamp(seg.start_ms)} --> {to_srt_timestamp(seg.end_ms)}\n")
            f.write(f"{seg.text.strip()}\n")
            
            if seg.translation:
                f.write(f"{seg.translation.strip()}\n")
            
            f.write("\n")
    
    logger.info(f"双语 SRT 已保存: {output_path}")


def save_vtt(
    segments: List[Segment],
    output_path: str,
    use_translation: bool = False
):
    """
    保存为 VTT 格式
    """
    with open(output_path, 'w', encoding='utf-8-sig') as f:
        # VTT 头
        f.write("WEBVTT\n\n")
        
        for i, seg in enumerate(segments):
            text = seg.translation if (use_translation and seg.translation) else seg.text
            
            if not text.strip():
                continue
            
            # 时间轴
            f.write(f"{to_vtt_timestamp(seg.start_ms)} --> {to_vtt_timestamp(seg.end_ms)}\n")
            
            # 文本
            f.write(f"{text.strip()}\n\n")
    
    logger.info(f"VTT 已保存: {output_path}")


def save_txt(
    segments: List[Segment],
    output_path: str,
    use_translation: bool = False,
    paragraph_gap_ms: int = 2000
):
    """
    保存为纯文本格式
    
    相邻片段间隔超过 paragraph_gap_ms 时插入空行
    """
    with open(output_path, 'w', encoding='utf-8-sig') as f:
        prev_end = 0
        
        for seg in segments:
            text = seg.translation if (use_translation and seg.translation) else seg.text
            
            if not text.strip():
                continue
            
            # 检查是否需要分段
            if prev_end > 0 and seg.start_ms - prev_end >= paragraph_gap_ms:
                f.write("\n")
            
            f.write(f"{text.strip()} ")
            prev_end = seg.end_ms
    
    logger.info(f"TXT 已保存: {output_path}")


class SubtitleExporter:
    """
    字幕导出器
    
    统一的导出接口
    """
    
    def __init__(self, config: Config):
        self.config = config
    
    def export(
        self,
        segments,
        output_path: str,
        format: str = "srt",
        align_to_audio: bool = True,
        audio_path: Optional[str] = None,
        dual_language: bool = False,
        use_translation: bool = False
    ):
        """
        Export subtitles
        
        Args:
            segments: subtitle segment list
            output_path: output file path
            format: output format (srt, vtt, txt)
            align_to_audio: whether to align to audio duration
            audio_path: audio file path (for alignment)
            dual_language: whether to output bilingual
            use_translation: whether to use translated text (single language)
        """
        # Duration alignment
        if align_to_audio and audio_path:
            duration = get_audio_duration_ms(audio_path)
            if duration > 0:
                segments = align_to_duration(segments, duration, mode="smart")
        
        # Ensure no overlap
        segments = ensure_no_overlap(segments)
        
        # Export
        format = format.lower()
        
        if format == "srt":
            if dual_language:
                save_dual_srt(segments, output_path)
            elif use_translation:
                save_srt(segments, output_path, use_translation=True)
            else:
                save_srt(segments, output_path)
        
        elif format == "vtt":
            save_vtt(segments, output_path)
        
        elif format == "txt":
            save_txt(segments, output_path)
        
        else:
            raise ValueError(f"不支持的格式: {format}")
    
    def export_all_formats(
        self,
        segments: List[Segment],
        output_dir: str,
        base_name: str,
        audio_path: Optional[str] = None
    ):
        """
        导出所有格式
        
        Args:
            segments: 字幕片段列表
            output_dir: 输出目录
            base_name: 基础文件名（不含扩展名）
            audio_path: 音频文件路径
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # SRT
        self.export(
            segments,
            str(output_dir / f"{base_name}.srt"),
            format="srt",
            audio_path=audio_path
        )
        
        # VTT
        self.export(
            segments,
            str(output_dir / f"{base_name}.vtt"),
            format="vtt",
            audio_path=audio_path
        )
        
        # TXT
        self.export(
            segments,
            str(output_dir / f"{base_name}.txt"),
            format="txt",
            audio_path=audio_path
        )
        
        # 双语 SRT（如果有翻译）
        has_translation = any(s.translation for s in segments)
        if has_translation:
            self.export(
                segments,
                str(output_dir / f"{base_name}_dual.srt"),
                format="srt",
                audio_path=audio_path,
                dual_language=True
            )
