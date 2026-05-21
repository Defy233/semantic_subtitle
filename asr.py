"""
ASR module - based on FunASR (Paraformer)

Paraformer is an end-to-end speech recognition model from Alibaba DAMO Academy,
excellent for Chinese ASR and supports word-level timestamps.
"""
import logging
import re
from typing import List, Optional
from pathlib import Path

from .types import Segment, Word, TranscriptionResult, Config, SegmentSource


logger = logging.getLogger(__name__)


def apply_postprocess(text: str) -> str:
    """
    Use FunASR official post-processing function to fix text format
    
    Automatically handles spacing and punctuation for Chinese and English
    """
    try:
        from funasr.utils.postprocess_utils import rich_transcription_postprocess
        text = rich_transcription_postprocess(text)
    except ImportError:
        logger.warning("rich_transcription_postprocess not available, skipping post-processing")
    except Exception as e:
        logger.warning(f"Post-processing failed: {e}")
    
    # Fix English capitalization after post-processing
    text = fix_capitalization(text)
    
    return text


def fix_capitalization(text: str) -> str:
    """
    Fix English capitalization issues in ASR output
    
    FunASR often outputs all lowercase. This function fixes:
    - First letter of each sentence
    - Known proper nouns (countries, organizations, etc.)
    - The pronoun "I"
    """
    if not text:
        return text
    
    # Check if text contains English
    if not re.search(r'[a-zA-Z]', text):
        return text
    
    # Fix standalone "i" -> "I"
    text = re.sub(r'\bi\b', 'I', text)
    
    # Fix "i'm" -> "I'm", "i've" -> "I've", "i'll" -> "I'll", "i'd" -> "I'd"
    text = re.sub(r"\bi('m|'ve|'ll|'d)\b", r"I\1", text)
    
    # Capitalize first letter after sentence-ending punctuation
    # Pattern: punctuation + space + lowercase letter
    def cap_after_punct(match):
        return match.group(1) + match.group(2).upper()
    
    text = re.sub(r'([.!?]\s+)([a-z])', cap_after_punct, text)
    
    # Capitalize first letter of text
    if text and text[0].islower():
        text = text[0].upper() + text[1:]
    
    # Known proper nouns mapping (common in international politics)
    proper_nouns = {
        # Countries and regions
        'china': 'China', 'united states': 'United States', 'us': 'US',
        'uk': 'UK', 'united kingdom': 'United Kingdom', 'russia': 'Russia',
        'japan': 'Japan', 'korea': 'Korea', 'india': 'India',
        'france': 'France', 'germany': 'Germany', 'italy': 'Italy',
        'spain': 'Spain', 'canada': 'Canada', 'australia': 'Australia',
        'brazil': 'Brazil', 'mexico': 'Mexico', 'ukraine': 'Ukraine',
        'turkey': 'Turkey', 'israel': 'Israel', 'iran': 'Iran',
        'iraq': 'Iraq', 'egypt': 'Egypt', 'saudi arabia': 'Saudi Arabia',
        'european union': 'European Union', 'eu': 'EU',
        'united nations': 'United Nations', 'un': 'UN',
        'nato': 'NATO', 'brics': 'BRICS', 'g7': 'G7', 'g20': 'G20',
        'africa': 'Africa', 'asia': 'Asia', 'europe': 'Europe',
        'america': 'America', 'middle east': 'Middle East',
        'taiwan': 'Taiwan', 'beijing': 'Beijing', 'shanghai': 'Shanghai',
        'washington': 'Washington', 'london': 'London', 'paris': 'Paris',
        'moscow': 'Moscow', 'tokyo': 'Tokyo', 'berlin': 'Berlin',
        # Political terms
        'congress': 'Congress', 'parliament': 'Parliament',
        'senate': 'Senate', 'president': 'President',
        'secretary': 'Secretary', 'minister': 'Minister',
        'republican': 'Republican', 'democrat': 'Democrat',
        'communist': 'Communist', 'conservative': 'Conservative',
        'liberal': 'Liberal', 'socialist': 'Socialist',
        'pentagon': 'Pentagon', 'white house': 'White House',
        'state department': 'State Department',
        'supreme court': 'Supreme Court',
        # Common names in politics
        'biden': 'Biden', 'trump': 'Trump', 'obama': 'Obama',
        'putin': 'Putin', 'xi': 'Xi', 'jinping': 'Jinping',
        'zelensky': 'Zelensky', 'macron': 'Macron',
        'blinken': 'Blinken', 'lavrov': 'Lavrov',
        # Month/Day
        'monday': 'Monday', 'tuesday': 'Tuesday', 'wednesday': 'Wednesday',
        'thursday': 'Thursday', 'friday': 'Friday', 'saturday': 'Saturday',
        'sunday': 'Sunday',
        'january': 'January', 'february': 'February', 'march': 'March',
        'april': 'April', 'june': 'June', 'july': 'July',
        'august': 'August', 'september': 'September', 'october': 'October',
        'november': 'November', 'december': 'December',
    }
    
    # Apply proper noun fixes (case-insensitive, whole word match)
    for lower, correct in sorted(proper_nouns.items(), key=lambda x: -len(x[0])):
        # Use word boundary matching, but handle multi-word nouns
        pattern = r'\b' + re.escape(lower) + r'\b'
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)
    
    return text


class ASRProcessor:
    """
    ASR Processor
    
    Uses FunASR's Paraformer model for speech recognition
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.model = None
        self._initialized = False
    
    def _init_model(self):
        """Lazy initialization of model"""
        if self._initialized:
            return
        
        try:
            from funasr import AutoModel
            
            logger.info(f"Loading ASR model: {self.config.asr_model}")
            
            self.model = AutoModel(
                model=self.config.asr_model,
                device=self.config.asr_device,
                vad_model="fsmn-vad",
                vad_model_revision="v2.0.4",
                punc_model="ct-punc-c",
                punc_model_revision="v2.0.4",
            )
            
            self._supports_timestamp = True
            logger.info("ASR model loaded (with timestamp support)")
            
        except Exception as e:
            logger.error(f"ASR model loading failed: {e}")
            raise
    
    def transcribe(self, audio_path: str) -> TranscriptionResult:
        """
        Transcribe audio file
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            TranscriptionResult: Transcription result
        """
        self._init_model()
        
        logger.info(f"Starting transcription: {audio_path}")
        
        duration_ms = self._get_audio_duration(audio_path)
        
        try:
            result = self.model.generate(
                input=audio_path,
                batch_size_s=60,
                timestamp=True,
            )
            
            logger.debug(f"FunASR raw return type: {type(result)}")
            if result:
                logger.debug(f"FunASR return length: {len(result)}")
                logger.debug(f"FunASR return type (first item): {type(result[0])}")
                if isinstance(result[0], dict):
                    logger.debug(f"FunASR return keys: {result[0].keys()}")
                    for k, v in result[0].items():
                        v_str = str(v)[:200]
                        logger.debug(f"  {k}: {v_str}")
            
            if not result or len(result) == 0:
                logger.warning("ASR returned empty result")
                return TranscriptionResult(
                    segments=[],
                    words=[],
                    duration_ms=duration_ms
                )
            
            segments, words = self._parse_result(result[0])
            
            logger.info(f"Transcription complete: {len(segments)} segments, {len(words)} words")
            
            return TranscriptionResult(
                segments=segments,
                words=words,
                duration_ms=duration_ms,
                language="zh"
            )
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise
    
    def _parse_result(self, result) -> tuple[List[Segment], List[Word]]:
        """
        Parse FunASR return result
        
        FunASR return format may vary, needs compatibility handling
        """
        segments = []
        words = []
        
        if not isinstance(result, dict):
            logger.warning(f"FunASR returned non-dict type: {type(result)}, trying to convert")
            if hasattr(result, '__dict__'):
                result = vars(result)
            elif hasattr(result, '_asdict'):
                result = result._asdict()
            else:
                logger.error(f"Cannot parse FunASR result: {type(result)}")
                return segments, words
        
        sentence_info = result.get("sentence_info", [])
        
        if sentence_info:
            logger.debug(f"Using sentence_info parsing, total {len(sentence_info)} sentences")
            for sent in sentence_info:
                if not isinstance(sent, dict):
                    if hasattr(sent, '__dict__'):
                        sent = vars(sent)
                    elif hasattr(sent, '_asdict'):
                        sent = sent._asdict()
                    else:
                        continue
                
                start_ms = int(sent.get("start_time", 0) or 0)
                end_ms = int(sent.get("end_time", 0) or 0)
                text = str(sent.get("text", "")).strip()
                
                # Apply post-processing to fix spacing
                text = apply_postprocess(text)
                
                if text:
                    segments.append(Segment(
                        start_ms=start_ms,
                        end_ms=end_ms,
                        text=text,
                        source=SegmentSource.ASR
                    ))
                
                word_info = sent.get("word_info", [])
                for w in word_info:
                    if not isinstance(w, dict):
                        if hasattr(w, '__dict__'):
                            w = vars(w)
                        elif hasattr(w, '_asdict'):
                            w = w._asdict()
                        else:
                            continue
                    
                    w_start = int(w.get("start_time", 0) or 0)
                    w_end = int(w.get("end_time", 0) or 0)
                    w_text = str(w.get("word", "")).strip()
                    
                    if w_text:
                        words.append(Word(
                            text=w_text,
                            start_ms=w_start,
                            end_ms=w_end
                        ))
        else:
            text = str(result.get("text", "")).strip()
            timestamp = result.get("timestamp", [])
            
            logger.debug(f"No sentence_info, text={text[:100]}, timestamp type={type(timestamp)}")
            
            # Apply post-processing
            text = apply_postprocess(text)
            
            if text and timestamp:
                for ts in timestamp:
                    if not isinstance(ts, dict):
                        continue
                    start_ms = int(ts.get("start", 0) or 0)
                    end_ms = int(ts.get("end", 0) or 0)
                    seg_text = str(ts.get("text", "")).strip()
                    seg_text = apply_postprocess(seg_text)
                    
                    if seg_text:
                        segments.append(Segment(
                            start_ms=start_ms,
                            end_ms=end_ms,
                            text=seg_text,
                            source=SegmentSource.ASR
                        ))
            
            if text and not segments:
                logger.info(f"ASR returned text but no timestamps, creating overall segment: {text[:50]}...")
                segments.append(Segment(
                    start_ms=0,
                    end_ms=0,
                    text=text,
                    source=SegmentSource.ASR
                ))
                
                # Keep spaces as Word entries to preserve spacing
                for char in text:
                    words.append(Word(
                        text=char,
                        start_ms=0,
                        end_ms=0
                    ))
        
        if segments and not words:
            logger.info(f"Building word-level timestamps from {len(segments)} segments")
            for seg in segments:
                for char in seg.text:
                    words.append(Word(
                        text=char,
                        start_ms=seg.start_ms,
                        end_ms=seg.end_ms
                    ))
        
        return segments, words
    
    def _get_audio_duration(self, audio_path: str) -> int:
        """Get audio duration in milliseconds"""
        try:
            import librosa
            duration_sec = librosa.get_duration(path=audio_path)
            return int(duration_sec * 1000)
        except Exception as e:
            logger.warning(f"Failed to get audio duration: {e}")
            return 0
    
    def transcribe_with_timestamps(self, audio_path: str) -> tuple[List[Segment], List[Word]]:
        """
        Transcribe and return word-level timestamps
        """
        result = self.transcribe(audio_path)
        return result.segments, result.words


class WhisperASRProcessor:
    """
    Alternative: Use faster-whisper as ASR backend
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.model = None
        self._initialized = False
    
    def _init_model(self):
        if self._initialized:
            return
        
        try:
            from faster_whisper import WhisperModel
            
            logger.info("Loading faster-whisper model: large-v3")
            
            self.model = WhisperModel(
                "large-v3",
                device=self.config.asr_device,
                compute_type="float16" if self.config.asr_device == "cuda" else "int8"
            )
            
            self._initialized = True
            logger.info("faster-whisper model loaded")
            
        except Exception as e:
            logger.error(f"Model loading failed: {e}")
            raise
    
    def transcribe(self, audio_path: str) -> TranscriptionResult:
        """Transcribe using faster-whisper"""
        self._init_model()
        
        logger.info(f"Starting transcription: {audio_path}")
        duration_ms = self._get_audio_duration(audio_path)
        
        try:
            segments_gen, info = self.model.transcribe(
                audio_path,
                word_timestamps=True,
                vad_filter=True,
            )
            
            segments = []
            words = []
            
            for seg in segments_gen:
                start_ms = int(seg.start * 1000)
                end_ms = int(seg.end * 1000)
                text = seg.text.strip()
                
                if text:
                    segments.append(Segment(
                        start_ms=start_ms,
                        end_ms=end_ms,
                        text=text,
                        source=SegmentSource.ASR
                    ))
                
                if seg.words:
                    for w in seg.words:
                        words.append(Word(
                            text=w.word.strip(),
                            start_ms=int(w.start * 1000),
                            end_ms=int(w.end * 1000),
                            confidence=w.probability
                        ))
            
            logger.info(f"Transcription complete: {len(segments)} segments")
            
            return TranscriptionResult(
                segments=segments,
                words=words,
                duration_ms=duration_ms,
                language=info.language
            )
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise
    
    def _get_audio_duration(self, audio_path: str) -> int:
        try:
            import librosa
            duration_sec = librosa.get_duration(path=audio_path)
            return int(duration_sec * 1000)
        except:
            return 0
