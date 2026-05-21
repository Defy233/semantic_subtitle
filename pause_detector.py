"""
音频停顿检测模块

通过分析音频信号检测停顿点，用于语义分割。
停顿点通常是句子边界的重要信号。
"""
import logging
import numpy as np
from typing import List, Tuple, Optional
from dataclasses import dataclass

from .types import PausePoint, Config

logger = logging.getLogger(__name__)


@dataclass
class AudioFeatures:
    """音频特征"""
    energy: np.ndarray          # 能量曲线
    zero_crossing_rate: np.ndarray  # 过零率
    times_ms: np.ndarray        # 时间轴（毫秒）


class PauseDetector:
    """
    音频停顿检测器
    
    检测音频中的停顿点，用于辅助语义分割
    
    核心思路：
    1. 计算音频的能量曲线
    2. 检测能量低于阈值的区域
    3. 过滤掉太短的停顿（可能是噪声）
    4. 返回停顿点列表
    """
    
    def __init__(self, config: Config):
        self.config = config
    
    def detect(self, audio_path: str) -> List[PausePoint]:
        """
        检测音频中的停顿点
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            List[PausePoint]: 停顿点列表
        """
        logger.info(f"检测停顿点: {audio_path}")
        
        # 加载音频
        audio, sr = self._load_audio(audio_path)
        
        # 计算音频特征
        features = self._compute_features(audio, sr)
        
        # 检测停顿区域
        pause_regions = self._detect_pause_regions(features)
        
        # 转换为停顿点
        pause_points = self._to_pause_points(pause_regions, features)
        
        logger.info(f"检测到 {len(pause_points)} 个停顿点")
        
        return pause_points
    
    def _load_audio(self, audio_path: str) -> Tuple[np.ndarray, int]:
        """加载音频文件"""
        import librosa
        
        # 加载为单声道，16kHz
        audio, sr = librosa.load(audio_path, sr=16000, mono=True)
        return audio, sr
    
    def _compute_features(
        self, 
        audio: np.ndarray, 
        sr: int,
        frame_length: int = 400,  # 25ms @ 16kHz
        hop_length: int = 160     # 10ms @ 16kHz
    ) -> AudioFeatures:
        """
        计算音频特征
        
        Args:
            audio: 音频信号
            sr: 采样率
            frame_length: 帧长度
            hop_length: 帧移
        """
        import librosa
        
        # 计算短时能量（RMS）
        energy = librosa.feature.rms(
            y=audio, 
            frame_length=frame_length, 
            hop_length=hop_length
        )[0]
        
        # 计算过零率
        zcr = librosa.feature.zero_crossing_rate(
            audio, 
            frame_length=frame_length, 
            hop_length=hop_length
        )[0]
        
        # 时间轴（毫秒）
        times_ms = librosa.times_like(energy, sr=sr, hop_length=hop_length) * 1000
        times_ms = times_ms.astype(int)
        
        return AudioFeatures(
            energy=energy,
            zero_crossing_rate=zcr,
            times_ms=times_ms
        )
    
    def _detect_pause_regions(
        self, 
        features: AudioFeatures
    ) -> List[Tuple[int, int]]:
        """
        检测停顿区域
        
        返回 [(start_ms, end_ms), ...] 格式的停顿区域列表
        """
        energy = features.energy
        times = features.times_ms
        
        # 自适应阈值：使用能量的百分位数
        threshold = self.config.pause_energy_threshold
        adaptive_threshold = np.percentile(energy, 10)  # 最低 10% 能量
        
        # 使用较小的阈值
        actual_threshold = min(threshold, adaptive_threshold)
        
        logger.debug(f"能量阈值: {actual_threshold:.4f}")
        
        # 找到低于阈值的帧
        low_energy_frames = energy < actual_threshold
        
        # 找到连续的低能量区域
        pause_regions = []
        in_pause = False
        pause_start = 0
        
        for i, is_low in enumerate(low_energy_frames):
            if is_low and not in_pause:
                # 进入停顿
                in_pause = True
                pause_start = i
            elif not is_low and in_pause:
                # 离开停顿
                in_pause = False
                pause_end = i
                pause_regions.append((pause_start, pause_end))
        
        # 处理结尾
        if in_pause:
            pause_regions.append((pause_start, len(low_energy_frames)))
        
        # 转换为毫秒并过滤
        pause_regions_ms = []
        for start_frame, end_frame in pause_regions:
            start_ms = times[start_frame]
            end_ms = times[min(end_frame, len(times) - 1)]
            duration = end_ms - start_ms
            
            # 过滤：太短或太长的停顿
            if (self.config.pause_min_duration_ms <= duration <= self.config.pause_max_duration_ms):
                pause_regions_ms.append((start_ms, end_ms))
        
        # 合并相邻的停顿区域
        pause_regions_ms = self._merge_regions(
            pause_regions_ms, 
            self.config.pause_merge_gap_ms
        )
        
        return pause_regions_ms
    
    def _merge_regions(
        self, 
        regions: List[Tuple[int, int]], 
        max_gap: int
    ) -> List[Tuple[int, int]]:
        """合并相邻的区域"""
        if not regions:
            return []
        
        merged = [regions[0]]
        
        for start, end in regions[1:]:
            prev_start, prev_end = merged[-1]
            
            if start - prev_end <= max_gap:
                # 合并
                merged[-1] = (prev_start, end)
            else:
                merged.append((start, end))
        
        return merged
    
    def _to_pause_points(
        self, 
        regions: List[Tuple[int, int]], 
        features: AudioFeatures
    ) -> List[PausePoint]:
        """将停顿区域转换为停顿点"""
        pause_points = []
        
        for start_ms, end_ms in regions:
            # 计算停顿期间的能量
            start_frame = np.searchsorted(features.times_ms, start_ms)
            end_frame = np.searchsorted(features.times_ms, end_ms)
            
            if start_frame < len(features.energy) and end_frame <= len(features.energy):
                avg_energy = np.mean(features.energy[start_frame:end_frame])
            else:
                avg_energy = 0
            
            # 计算置信度：停顿越长、能量越低，置信度越高
            duration = end_ms - start_ms
            duration_score = min(1.0, duration / 500)  # 500ms 为满分
            energy_score = 1.0 - min(1.0, avg_energy / self.config.pause_energy_threshold)
            
            confidence = 0.6 * duration_score + 0.4 * energy_score
            
            pause_points.append(PausePoint(
                timestamp_ms=(start_ms + end_ms) // 2,  # 使用中点
                duration_ms=duration,
                energy=avg_energy,
                confidence=confidence
            ))
        
        return pause_points
    
    def get_split_points(
        self, 
        audio_path: str,
        min_confidence: float = 0.3
    ) -> List[int]:
        """
        获取分割点（简化接口）
        
        Args:
            audio_path: 音频文件路径
            min_confidence: 最小置信度阈值
            
        Returns:
            List[int]: 分割点时间戳列表（毫秒）
        """
        pause_points = self.detect(audio_path)
        
        return [
            p.timestamp_ms 
            for p in pause_points 
            if p.confidence >= min_confidence
        ]


class VADPauseDetector:
    """
    基于 VAD（语音活动检测）的停顿检测
    
    使用 Silero VAD 或 WebRTC VAD 进行更精确的检测
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.model = None
    
    def _init_model(self):
        """初始化 Silero VAD 模型"""
        if self.model is not None:
            return
        
        try:
            import torch
            
            # 加载 Silero VAD
            self.model, utils = torch.hub.load(
                repo_or_dir='snakers4/silero-vad',
                model='silero_vad',
                force_reload=False
            )
            self.model.eval()
            
            logger.info("Silero VAD 模型加载完成")
            
        except Exception as e:
            logger.warning(f"Silero VAD 加载失败，回退到能量检测: {e}")
            self.model = None
    
    def detect(self, audio_path: str) -> List[PausePoint]:
        """使用 VAD 检测停顿"""
        self._init_model()
        
        if self.model is None:
            # 回退到能量检测
            return PauseDetector(self.config).detect(audio_path)
        
        import torch
        import librosa
        
        # 加载音频
        audio, sr = librosa.load(audio_path, sr=16000, mono=True)
        audio_tensor = torch.from_numpy(audio)
        
        # VAD 检测
        speech_timestamps = self._get_speech_timestamps(audio_tensor)
        
        # 从语音时间戳推导停顿
        pause_points = self._speech_to_pauses(speech_timestamps, len(audio), sr)
        
        return pause_points
    
    def _get_speech_timestamps(self, audio: 'torch.Tensor') -> List[dict]:
        """获取语音时间戳"""
        import torch
        
        window_size_samples = 512  # Silero VAD 窗口大小
        
        speech_timestamps = []
        current_speech = None
        
        for i in range(0, len(audio), window_size_samples):
            chunk = audio[i:i + window_size_samples]
            
            if len(chunk) < window_size_samples:
                break
            
            speech_prob = self.model(chunk, 16000).item()
            is_speech = speech_prob > 0.5
            
            if is_speech and current_speech is None:
                current_speech = {'start': i, 'end': i + window_size_samples}
            elif is_speech and current_speech is not None:
                current_speech['end'] = i + window_size_samples
            elif not is_speech and current_speech is not None:
                speech_timestamps.append(current_speech)
                current_speech = None
        
        if current_speech is not None:
            speech_timestamps.append(current_speech)
        
        return speech_timestamps
    
    def _speech_to_pauses(
        self, 
        speech_timestamps: List[dict], 
        audio_length: int,
        sr: int
    ) -> List[PausePoint]:
        """从语音时间戳推导停顿点"""
        pause_points = []
        
        prev_end = 0
        
        for speech in speech_timestamps:
            start = speech['start']
            end = speech['end']
            
            # 停顿 = 上一个语音结束到当前语音开始
            if start > prev_end:
                pause_duration_samples = start - prev_end
                pause_duration_ms = int(pause_duration_samples / sr * 1000)
                
                if pause_duration_ms >= self.config.pause_min_duration_ms:
                    pause_points.append(PausePoint(
                        timestamp_ms=int((prev_end + start) / 2 / sr * 1000),
                        duration_ms=pause_duration_ms,
                        energy=0,  # VAD 不提供能量信息
                        confidence=min(1.0, pause_duration_ms / 500)
                    ))
            
            prev_end = end
        
        return pause_points
