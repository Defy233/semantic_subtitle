"""
LLM 语义分割模块

使用大语言模型（如 Qwen）进行语义理解和句子分割
"""
import logging
import json
import re
from typing import List, Tuple, Optional

from .types import Segment, Word, Config, SegmentSource, join_words

logger = logging.getLogger(__name__)


class LLMSemanticSplitter:
    """
    LLM 语义分割器
    
    使用 LLM 理解文本语义，进行更智能的句子分割
    
    核心思路：
    1. 将 ASR 输出文本发送给 LLM
    2. LLM 返回带分割标记的结果
    3. 解析分割结果，映射回时间戳
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.client = None
        self._initialized = False
    
    def _init_client(self):
        """初始化 OpenAI 客户端"""
        if self._initialized:
            return
        
        try:
            from openai import OpenAI
            
            self.client = OpenAI(
                api_key=self.config.llm_api_key,
                base_url=self.config.llm_base_url,
            )
            
            self._initialized = True
            logger.info(f"LLM 客户端初始化完成: {self.config.llm_base_url}")
            
        except Exception as e:
            logger.error(f"LLM 客户端初始化失败: {e}")
            raise
    
    def split_text(
        self, 
        text: str,
        max_chars_per_segment: int = 50
    ) -> List[Tuple[str, int, int]]:
        """
        使用 LLM 分割文本
        
        Args:
            text: 输入文本
            max_chars_per_segment: 每段最大字符数
            
        Returns:
            List[Tuple[str, int, int]]: [(句子文本, 开始位置, 结束位置), ...]
        """
        self._init_client()
        
        if not text.strip():
            return []
        
        prompt = self._build_split_prompt(text, max_chars_per_segment)
        
        try:
            response = self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=[
                    {"role": "system", "content": "你是一个专业的文本分割助手。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.llm_max_tokens,
                temperature=self.config.llm_temperature,
            )
            
            result = response.choices[0].message.content
            
            # 解析结果
            sentences = self._parse_split_result(result, text)
            
            logger.info(f"LLM 分割完成: {len(sentences)} 个句子")
            
            return sentences
            
        except Exception as e:
            logger.error(f"LLM 分割失败: {e}")
            # 回退到简单分割
            return self._fallback_split(text)
    
    def _build_split_prompt(self, text: str, max_chars: int) -> str:
        """构建分割提示词"""
        return f"""请将以下文本按语义分割为完整的句子。

要求：
1. 每个句子应该是语义完整的
2. 每个句子不超过 {max_chars} 个字符
3. 保持原文顺序，不要修改任何文字
4. 输出格式：每行一个句子，用 [SEP] 分隔

原文：
{text}

请输出分割后的句子（用 [SEP] 分隔）："""
    
    def _parse_split_result(
        self, 
        result: str, 
        original_text: str
    ) -> List[Tuple[str, int, int]]:
        """解析 LLM 返回的分割结果"""
        # 尝试解析 [SEP] 分隔的结果
        if "[SEP]" in result:
            parts = result.split("[SEP]")
        else:
            # 尝试按换行分割
            parts = result.strip().split("\n")
        
        sentences = []
        current_pos = 0
        
        for part in parts:
            sent_text = part.strip()
            if not sent_text:
                continue
            
            # 在原文中查找位置
            # 注意：LLM 可能稍微修改了文本，需要模糊匹配
            pos = self._find_text_position(sent_text, original_text, current_pos)
            
            if pos >= 0:
                sentences.append((
                    sent_text,
                    pos,
                    pos + len(sent_text)
                ))
                current_pos = pos + len(sent_text)
            else:
                # 找不到位置，追加到最后
                if sentences:
                    # 扩展上一个句子
                    prev_text, prev_start, prev_end = sentences[-1]
                    sentences[-1] = (
                        prev_text + sent_text,
                        prev_start,
                        prev_end + len(sent_text)
                    )
        
        return sentences
    
    def _find_text_position(
        self, 
        text: str, 
        source: str, 
        start_from: int = 0
    ) -> int:
        """在源文本中查找目标文本的位置"""
        # 精确匹配
        pos = source.find(text, start_from)
        if pos >= 0:
            return pos
        
        # 模糊匹配：去除空格和标点差异
        normalized_text = re.sub(r'\s+', '', text)
        normalized_source = re.sub(r'\s+', '', source[start_from:])
        
        pos = normalized_source.find(normalized_text)
        if pos >= 0:
            # 尝试映射回原位置
            return start_from + pos
        
        return -1
    
    def _fallback_split(self, text: str) -> List[Tuple[str, int, int]]:
        """回退方案：按标点分割"""
        pattern = r'([.!?。！？]+)'
        parts = re.split(pattern, text)
        
        sentences = []
        current_text = ""
        current_start = 0
        
        for part in parts:
            if not part:
                continue
            
            current_text += part
            
            if re.match(pattern, part):
                sent_text = current_text.strip()
                if sent_text:
                    sentences.append((
                        sent_text,
                        current_start,
                        current_start + len(sent_text)
                    ))
                current_start += len(current_text)
                current_text = ""
        
        if current_text.strip():
            sentences.append((
                current_text.strip(),
                current_start,
                len(text)
            ))
        
        return sentences
    
    def split_words(self, words: List[Word]) -> List[Tuple[List[Word], str]]:
        """
        将词列表分割为句子
        
        Args:
            words: 词列表（带时间戳）
            
        Returns:
            List[Tuple[List[Word], str]]: [(词列表, 句子文本), ...]
        """
        if not words:
            return []
        
        # 合并为完整文本
        full_text = join_words(words)
        
        # LLM 分割
        sentence_spans = self.split_text(full_text)
        
        if not sentence_spans:
            return [(words, full_text)]
        
        # 将词分配到句子
        result = []
        word_idx = 0
        char_idx = 0
        
        for sent_text, start_char, end_char in sentence_spans:
            sent_words = []
            
            while word_idx < len(words):
                word = words[word_idx]
                word_start = char_idx
                word_end = char_idx + len(word.text)
                
                if word_end <= end_char:
                    sent_words.append(word)
                    word_idx += 1
                    char_idx = word_end
                elif word_start < end_char:
                    sent_words.append(word)
                    word_idx += 1
                    char_idx = word_end
                    break
                else:
                    break
            
            if sent_words:
                result.append((sent_words, sent_text))
        
        # 处理剩余
        if word_idx < len(words):
            remaining_words = words[word_idx:]
            remaining_text = join_words(remaining_words)
            result.append((remaining_words, remaining_text))
        
        return result


class LLMTranslator:
    """
    LLM 翻译器
    
    使用本地 Qwen 进行翻译
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.client = None
        self._initialized = False
    
    def _init_client(self):
        if self._initialized:
            return
        
        try:
            from openai import OpenAI
            
            self.client = OpenAI(
                api_key=self.config.llm_api_key,
                base_url=self.config.llm_base_url,
            )
            
            self._initialized = True
            logger.info("翻译客户端初始化完成")
            
        except Exception as e:
            logger.error(f"翻译客户端初始化失败: {e}")
            raise
    
    def translate(
        self, 
        text: str,
        source_lang: str = "中文",
        target_lang: str = "英文"
    ) -> str:
        """
        翻译文本
        
        Args:
            text: 源文本
            source_lang: 源语言
            target_lang: 目标语言
            
        Returns:
            str: 翻译结果
        """
        self._init_client()
        
        if not text.strip():
            return ""
        
        prompt = f"请将以下{source_lang}翻译成{target_lang}，只输出翻译结果，不要解释：\n\n{text}"
        
        try:
            response = self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.llm_max_tokens,
                temperature=0.3,
            )
            
            translation = response.choices[0].message.content.strip()
            
            logger.debug(f"翻译: {text[:20]}... -> {translation[:20]}...")
            
            return translation
            
        except Exception as e:
            logger.error(f"翻译失败: {e}")
            return ""
    
    def translate_batch(
        self, 
        texts: List[str],
        source_lang: str = "中文",
        target_lang: str = "英文"
    ) -> List[str]:
        """
        Batch translate with context awareness
        """
        self._init_client()
        
        if not texts:
            return []
        
        system_prompt = self.config.translation_prompt
        
        # Build batch request with context
        numbered_input = "\n".join(f"[{i+1}] {t}" for i, t in enumerate(texts))
        
        prompt = f"""{system_prompt}

以下是连续的字幕文本，请保持上下文一致性进行翻译。
保持编号格式输出，每行一条：
[1] 翻译结果
[2] 翻译结果
...

原文：
{numbered_input}"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.llm_max_tokens * 2,
                temperature=0.3,
            )
            
            result = response.choices[0].message.content
            
            translations = self._parse_batch_result(result, len(texts))
            
            return translations
            
        except Exception as e:
            logger.error(f"Batch translation failed: {e}")
            return [""] * len(texts)
    
    def _parse_batch_result(self, result: str, expected_count: int) -> List[str]:
        """解析批量翻译结果"""
        parts = re.split(r'\[(\d+)\]\s*', result)
        
        translations = {}
        for i in range(1, len(parts) - 1, 2):
            num = int(parts[i])
            text = parts[i + 1].strip()
            translations[num] = text
        
        return [translations.get(i + 1, "") for i in range(expected_count)]
    
    def translate_segments(
        self, 
        segments: List[Segment],
        source_lang: str = "中文",
        target_lang: str = "英文"
    ) -> List[Segment]:
        """
        翻译字幕片段（自动分批）
        """
        BATCH_SIZE = 20  # 每批最多 20 条
        
        all_translations = []
        
        for i in range(0, len(segments), BATCH_SIZE):
            batch = segments[i:i + BATCH_SIZE]
            texts = [seg.text for seg in batch]
            
            logger.info(f"翻译批次 {i // BATCH_SIZE + 1}/{(len(segments) - 1) // BATCH_SIZE + 1}，共 {len(texts)} 条")
            
            translations = self.translate_batch(texts, source_lang, target_lang)
            all_translations.extend(translations)
        
        result = []
        for seg, trans in zip(segments, all_translations):
            result.append(Segment(
                start_ms=seg.start_ms,
                end_ms=seg.end_ms,
                text=seg.text,
                translation=trans if trans else None,
                source=seg.source
            ))
        
        return result
