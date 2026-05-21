"""
多模态融合分割模块

融合三种分割信号：
1. 音频停顿检测
2. NLP 句子分割
3. LLM 语义理解

输出最优的分割结果
"""
import logging
from typing import List, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict

from .types import (
    Segment, Word, PausePoint, SplitPoint, Config, 
    TranscriptionResult, SegmentSource, join_words
)
from .pause_detector import PauseDetector
from .nlp_splitter import NLPSentenceSplitter, SimpleSentenceSplitter
from .llm_splitter import LLMSemanticSplitter

logger = logging.getLogger(__name__)


@dataclass
class SplitCandidate:
    """分割候选点"""
    timestamp_ms: int
    sources: List[SegmentSource]
    confidence: float
    reason: str


class MultimodalFusionSplitter:
    """
    多模态融合分割器
    
    核心思路：
    1. 从三个来源获取分割候选点
    2. 对齐和融合候选点
    3. 根据置信度选择最终分割点
    4. 应用分割点生成最终片段
    """
    
    # 对齐容差（毫秒）
    ALIGN_TOLERANCE_MS = 500
    
    def __init__(self, config: Config):
        self.config = config
        
        # 初始化各模块
        self.pause_detector = PauseDetector(config)
        self.nlp_splitter = NLPSentenceSplitter(config)
        self.llm_splitter = LLMSemanticSplitter(config)
    
    def split(
        self, 
        audio_path: str,
        transcription: TranscriptionResult,
        use_pause: bool = True,
        use_nlp: bool = True,
        use_llm: bool = True
    ) -> List[Segment]:
        """
        多模态分割
        
        Args:
            audio_path: 音频文件路径
            transcription: ASR 转写结果
            use_pause: 是否使用音频停顿检测
            use_nlp: 是否使用 NLP 分句
            use_llm: 是否使用 LLM 分割
            
        Returns:
            List[Segment]: 分割后的字幕片段
        """
        logger.info("开始多模态融合分割...")
        
        # 1. 收集各来源的分割候选点
        candidates = []
        
        if use_pause:
            pause_points = self._get_pause_candidates(audio_path)
            candidates.extend(pause_points)
            logger.info(f"音频停顿候选点: {len(pause_points)}")
        
        if use_nlp and (transcription.words or transcription.segments):
            nlp_points = self._get_nlp_candidates(transcription.words if transcription.words else [])
            candidates.extend(nlp_points)
            logger.info(f"NLP 分句候选点: {len(nlp_points)}")
        
        if use_llm and (transcription.words or transcription.segments):
            llm_points = self._get_llm_candidates(transcription.words if transcription.words else [])
            candidates.extend(llm_points)
            logger.info(f"LLM 分割候选点: {len(llm_points)}")
        
        # 2. 融合候选点
        fused_points = self._fuse_candidates(candidates)
        logger.info(f"融合后分割点: {len(fused_points)}")
        
        # 3. 应用分割点
        items = transcription.words if transcription.words else transcription.segments
        
        if not items:
            logger.warning("ASR 无任何输出，无法分割")
            return []
        
        # 调试：检查 items 的时间戳
        if items:
            sample = items[0]
            logger.info(f"items 类型: {type(sample).__name__}")
            logger.info(f"items 数量: {len(items)}")
            logger.info(f"首项时间: {sample.start_ms}ms - {sample.end_ms}ms")
            logger.info(f"末项时间: {items[-1].start_ms}ms - {items[-1].end_ms}ms")
            
            # 检查时间戳是否全为 0
            all_zero = all(item.start_ms == 0 and item.end_ms == 0 for item in items)
            if all_zero:
                logger.warning("All timestamps are 0, using text-only split mode")
                segments = self._split_by_punctuation_only(items, transcription.duration_ms)
                # Still run post-processing to enforce length constraints
                segments = self._postprocess_segments(segments, transcription.duration_ms)
                return segments
        
        segments = self._apply_split_points(
            items,
            fused_points,
            transcription.duration_ms
        )
        
        logger.info(f"最终片段数: {len(segments)}")
        
        return segments
    
    def _get_pause_candidates(self, audio_path: str) -> List[SplitCandidate]:
        """从音频停顿获取分割候选点"""
        pause_points = self.pause_detector.detect(audio_path)
        
        candidates = []
        for pp in pause_points:
            candidates.append(SplitCandidate(
                timestamp_ms=pp.timestamp_ms,
                sources=[SegmentSource.PAUSE],
                confidence=pp.confidence * self.config.weight_pause,
                reason=f"停顿 {pp.duration_ms}ms, 能量={pp.energy:.4f}"
            ))
        
        return candidates
    
    def _get_nlp_candidates(self, words: List[Word]) -> List[SplitCandidate]:
        """从 NLP 分句获取分割候选点"""
        # 使用 NLP 分割词列表
        sentence_groups = self.nlp_splitter.split_words(words)
        
        candidates = []
        for i, (sent_words, sent_text) in enumerate(sentence_groups[:-1]):
            # 每个句子结束位置是一个分割候选点
            if sent_words:
                # 使用最后一个词的结束时间
                end_time = sent_words[-1].end_ms
                candidates.append(SplitCandidate(
                    timestamp_ms=end_time,
                    sources=[SegmentSource.NLP],
                    confidence=self.config.weight_nlp,
                    reason=f"NLP 句子边界: {sent_text[-20:] if len(sent_text) > 20 else sent_text}"
                ))
        
        return candidates
    
    def _get_llm_candidates(self, words: List[Word]) -> List[SplitCandidate]:
        """从 LLM 分割获取分割候选点"""
        # 使用 LLM 分割词列表
        sentence_groups = self.llm_splitter.split_words(words)
        
        candidates = []
        for i, (sent_words, sent_text) in enumerate(sentence_groups[:-1]):
            if sent_words:
                end_time = sent_words[-1].end_ms
                candidates.append(SplitCandidate(
                    timestamp_ms=end_time,
                    sources=[SegmentSource.LLM],
                    confidence=self.config.weight_llm,
                    reason=f"LLM 语义分割: {sent_text[-20:] if len(sent_text) > 20 else sent_text}"
                ))
        
        return candidates
    
    def _fuse_candidates(
        self, 
        candidates: List[SplitCandidate]
    ) -> List[SplitPoint]:
        """
        融合候选点
        
        将时间相近的候选点合并，计算综合置信度
        """
        if not candidates:
            return []
        
        # 按时间排序
        candidates.sort(key=lambda x: x.timestamp_ms)
        
        # 分组：时间相近的候选点归为一组
        groups = []
        current_group = [candidates[0]]
        
        for cand in candidates[1:]:
            # 如果与当前组最后一个候选点时间相近
            if cand.timestamp_ms - current_group[-1].timestamp_ms <= self.ALIGN_TOLERANCE_MS:
                current_group.append(cand)
            else:
                groups.append(current_group)
                current_group = [cand]
        
        groups.append(current_group)
        
        # 融合每组
        fused_points = []
        
        for group in groups:
            # 计算加权平均时间
            total_weight = sum(c.confidence for c in group)
            if total_weight == 0:
                avg_time = sum(c.timestamp_ms for c in group) / len(group)
            else:
                avg_time = sum(c.timestamp_ms * c.confidence for c in group) / total_weight
            
            # 收集所有来源
            sources = list(set(s for c in group for s in c.sources))
            
            # 计算综合置信度
            # 多来源支持 = 加分
            base_confidence = total_weight
            source_bonus = 0.2 * (len(sources) - 1)  # 每多一个来源加 0.2
            final_confidence = min(1.0, base_confidence + source_bonus)
            
            # 构建原因说明
            reasons = [c.reason for c in group]
            
            fused_points.append(SplitPoint(
                timestamp_ms=int(avg_time),
                sources=sources,
                confidence=final_confidence,
                reason=" | ".join(reasons[:2])  # 只保留前两个原因
            ))
        
        return fused_points
    
    def _apply_split_points(
        self,
        items: List,  # List[Word] or List[Segment]
        split_points: List[SplitPoint],
        total_duration_ms: int
    ) -> List[Segment]:
        """
        应用分割点，生成最终片段
        """
        if not items:
            return []
        
        # 如果没有分割点，返回原始片段
        if not split_points:
            if isinstance(items[0], Word):
                return self._words_to_segments(items)
            else:
                return items
        
        # 按分割点切分
        segments = []
        current_start_ms = 0
        current_items = []
        
        split_times = sorted([sp.timestamp_ms for sp in split_points])
        
        for item in items:
            item_end = item.end_ms
            
            # 检查是否应该在此处分割
            should_split = False
            split_time = None
            
            for st in split_times:
                if current_start_ms < st <= item_end:
                    should_split = True
                    split_time = st
                    break
            
            if should_split and current_items:
                # 生成片段
                seg = self._create_segment(current_items, current_start_ms, split_time)
                if seg:
                    segments.append(seg)
                
                current_start_ms = split_time
                current_items = [item]
            else:
                current_items.append(item)
        
        # 处理剩余
        if current_items:
            seg = self._create_segment(current_items, current_start_ms, total_duration_ms)
            if seg:
                segments.append(seg)
        
        # 后处理：确保片段满足约束
        segments = self._postprocess_segments(segments, total_duration_ms)
        
        return segments
    
    def _words_to_segments(self, words: List[Word]) -> List[Segment]:
        """将词列表转為片段列表"""
        if not words:
            return []
        
        segments = []
        current_words = []
        
        for word in words:
            current_words.append(word)
            
            # 简单策略：按标点分割
            if word.text and word.text[-1] in '.!?。！？':
                text = join_words(current_words)
                segments.append(Segment(
                    start_ms=current_words[0].start_ms,
                    end_ms=current_words[-1].end_ms,
                    text=text.strip(),
                    source=SegmentSource.FUSED
                ))
                current_words = []
        
        # 处理剩余
        if current_words:
            text = join_words(current_words)
            segments.append(Segment(
                start_ms=current_words[0].start_ms,
                end_ms=current_words[-1].end_ms,
                text=text.strip(),
                source=SegmentSource.FUSED
            ))
        
        return segments
    
    def _create_segment(
        self, 
        items: List,
        start_ms: int,
        end_ms: int
    ) -> Optional[Segment]:
        """创建片段"""
        if not items:
            return None
        
        if isinstance(items[0], Word):
            text = join_words(items)
            actual_start = items[0].start_ms
            actual_end = items[-1].end_ms
        else:
            text = ' '.join(s.text for s in items)
            actual_start = items[0].start_ms
            actual_end = items[-1].end_ms
        
        text = text.strip()
        if not text:
            return None
        
        return Segment(
            start_ms=max(start_ms, actual_start),
            end_ms=min(end_ms, actual_end),
            text=text,
            source=SegmentSource.FUSED
        )
    
    def _split_by_punctuation_only(
        self,
        items: List,
        total_duration_ms: int
    ) -> List[Segment]:
        """
        纯文本分割模式（无时间戳时使用）
        
        按标点分割文本，然后按字符数比例分配时间
        """
        # 合并所有文本
        full_text = join_words(items)
        
        logger.info(f"纯文本分割模式，总文本长度: {len(full_text)}")
        
        # 按句子结束标点分割
        import re
        sentences = re.split(r'([.!?。！？]+)', full_text)
        
        # 合并标点
        merged_sentences = []
        for i, part in enumerate(sentences):
            if part.strip():
                if re.match(r'^[.!?。！？]+$', part):
                    if merged_sentences:
                        merged_sentences[-1] += part
                else:
                    merged_sentences.append(part)
        
        # 过滤空句子
        merged_sentences = [s.strip() for s in merged_sentences if s.strip()]
        
        logger.info(f"分割为 {len(merged_sentences)} 个句子")
        
        if not merged_sentences:
            return []
        
        # 按字符比例分配时间
        total_chars = sum(len(s) for s in merged_sentences)
        segments = []
        current_start = 0
        
        for sent in merged_sentences:
            char_ratio = len(sent) / total_chars
            duration = int(total_duration_ms * char_ratio)
            end = current_start + duration
            
            segments.append(Segment(
                start_ms=current_start,
                end_ms=end,
                text=sent,
                source=SegmentSource.FUSED
            ))
            
            current_start = end
        
        # 确保最后一个片段到达终点
        if segments:
            segments[-1].end_ms = total_duration_ms
        
        return segments
    
    def _postprocess_segments(
        self, 
        segments: List[Segment],
        total_duration_ms: int
    ) -> List[Segment]:
        """Post-processing: ensure segments meet constraints"""
        if not segments:
            return []
        
        result = []
        
        for seg in segments:
            # Filter too-short segments
            if seg.duration_ms < self.config.min_segment_duration_ms:
                if result:
                    prev = result[-1]
                    result[-1] = Segment(
                        start_ms=prev.start_ms,
                        end_ms=seg.end_ms,
                        text=prev.text + seg.text,
                        source=prev.source
                    )
                continue
            
            result.append(seg)
        
        # Now split any segments that are too long (after merging)
        final = []
        for seg in result:
            if len(seg.text) > self.config.max_chars_per_segment or seg.duration_ms > self.config.max_segment_duration_ms:
                split_segs = self._split_long_segment(seg)
                final.extend(split_segs)
            else:
                final.append(seg)
        
        # Re-distribute time proportionally based on character count
        # This fixes time misalignment especially when timestamps were all zero
        final = self._redistribute_time(final, total_duration_ms)
        
        # Ensure continuity
        final = self._ensure_continuity(final, total_duration_ms)
        
        return final
    
    def _redistribute_time(
        self,
        segments: List[Segment],
        total_duration_ms: int
    ) -> List[Segment]:
        """Re-distribute time proportionally based on character count"""
        if not segments or total_duration_ms <= 0:
            return segments
        
        total_chars = sum(len(s.text) for s in segments)
        if total_chars == 0:
            return segments
        
        current_start = 0
        result = []
        
        for i, seg in enumerate(segments):
            char_ratio = len(seg.text) / total_chars
            
            if i == len(segments) - 1:
                # Last segment gets remaining time
                end = total_duration_ms
            else:
                end = current_start + int(total_duration_ms * char_ratio)
            
            result.append(Segment(
                start_ms=current_start,
                end_ms=end,
                text=seg.text,
                translation=seg.translation,
                source=seg.source
            ))
            
            current_start = end
        
        return result
    
    def _split_long_segment(self, seg: Segment) -> List[Segment]:
        """Split overly long segments at natural break points"""
        import re
        
        max_chars = self.config.max_chars_per_segment
        
        if len(seg.text) <= max_chars:
            return [seg]
        
        # Split at all natural punctuation: sentence-enders, commas, semicolons, colons
        # Keep the punctuation with the preceding text
        parts = re.split(r'((?<=[.!?。！？，,；;：:])\s*)', seg.text)
        parts = [p for p in parts if p.strip()]
        
        if not parts or len(parts) == 1:
            # No punctuation found, force split at max_chars
            return self._force_split(seg, max_chars)
        
        segments = []
        current_text = ""
        current_start = seg.start_ms
        
        for part in parts:
            candidate = current_text + part
            
            if len(candidate) > max_chars and current_text:
                # Emit current segment
                ratio = len(current_text) / len(seg.text)
                duration = int(seg.duration_ms * ratio)
                
                if duration >= self.config.min_segment_duration_ms:
                    segments.append(Segment(
                        start_ms=current_start,
                        end_ms=current_start + duration,
                        text=current_text.strip(),
                        source=seg.source
                    ))
                    current_start += duration
                
                current_text = part
            else:
                current_text = candidate
        
        # Emit remaining
        if current_text.strip():
            segments.append(Segment(
                start_ms=current_start,
                end_ms=seg.end_ms,
                text=current_text.strip(),
                source=seg.source
            ))
        
        # If still too long after splitting (no punctuation), force split
        if any(len(s.text) > max_chars for s in segments):
            result = []
            for s in segments:
                if len(s.text) > max_chars:
                    result.extend(self._force_split(s, max_chars))
                else:
                    result.append(s)
            return result
        
        return segments if segments else [seg]
    
    def _force_split(self, seg: Segment, max_chars: int) -> List[Segment]:
        """Force split text at max_chars boundary (last resort)"""
        import re
        
        segments = []
        text = seg.text
        current_start = seg.start_ms
        
        # CJK-friendly split: prefer breaking at punctuation, then spaces, then hard cut
        split_pattern = re.compile(r'([，,。.！!？?；;：:\s])')
        
        while len(text) > max_chars:
            split_pos = max_chars
            
            # Strategy 1: Find last CJK or Latin punctuation before max_chars
            last_punct = -1
            for m in split_pattern.finditer(text):
                if m.start() < max_chars:
                    last_punct = m.end()  # Keep punctuation with preceding text
                else:
                    break
            
            if last_punct > max_chars // 2:
                split_pos = last_punct
            else:
                # Strategy 2: Find last space before max_chars
                for i in range(max_chars - 1, max_chars // 2, -1):
                    if i < len(text) and text[i] == ' ':
                        split_pos = i + 1
                        break
            
            chunk = text[:split_pos].strip()
            if not chunk:
                split_pos = max_chars
                chunk = text[:split_pos].strip()
            
            ratio = len(chunk) / len(seg.text)
            duration = max(int(seg.duration_ms * ratio), self.config.min_segment_duration_ms)
            
            segments.append(Segment(
                start_ms=current_start,
                end_ms=current_start + duration,
                text=chunk,
                source=seg.source
            ))
            
            current_start += duration
            text = text[split_pos:].strip()
        
        if text:
            segments.append(Segment(
                start_ms=current_start,
                end_ms=seg.end_ms,
                text=text,
                source=seg.source
            ))
        
        return segments if segments else [seg]
    
    def _ensure_continuity(
        self, 
        segments: List[Segment],
        total_duration_ms: int
    ) -> List[Segment]:
        """确保片段时间连续"""
        if len(segments) < 2:
            return segments
        
        result = [segments[0]]
        
        for i in range(1, len(segments)):
            prev = result[-1]
            curr = segments[i]
            
            # 确保当前片段开始时间 >= 上一片段结束时间
            new_start = max(curr.start_ms, prev.end_ms)
            
            if new_start >= curr.end_ms:
                # 时间冲突，跳过此片段或合并
                continue
            
            result.append(Segment(
                start_ms=new_start,
                end_ms=curr.end_ms,
                text=curr.text,
                translation=curr.translation,
                source=curr.source
            ))
        
        return result
