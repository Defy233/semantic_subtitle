"""
NLP 分句模块

使用 spaCy 进行句子分割
"""
import logging
import re
from typing import List, Tuple, Optional

from .types import Word, Config, join_words

logger = logging.getLogger(__name__)


class NLPSentenceSplitter:
    """
    NLP 句子分割器
    
    使用 spaCy 进行句子边界检测
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.nlp = None
        self._initialized = False
    
    def _init_model(self):
        """延迟初始化 spaCy 模型"""
        if self._initialized:
            return
        
        try:
            import spacy
            
            model_name = self.config.nlp_model
            
            # 尝试加载模型
            try:
                self.nlp = spacy.load(model_name)
            except OSError:
                # 模型未安装，尝试下载
                logger.info(f"下载 spaCy 模型: {model_name}")
                from spacy.cli import download
                download(model_name)
                self.nlp = spacy.load(model_name)
            
            # 添加句子分割器（如果模型没有）
            if 'sentencizer' not in self.nlp.pipe_names:
                self.nlp.add_pipe('sentencizer')
            
            self._initialized = True
            logger.info(f"spaCy 模型加载完成: {model_name}")
            
        except Exception as e:
            logger.warning(f"spaCy 加载失败: {e}")
            self.nlp = None
            self._initialized = True  # 标记为已尝试，避免重复
    
    def split_text(self, text: str) -> List[Tuple[str, int, int]]:
        """
        分割文本为句子
        
        Args:
            text: 输入文本
            
        Returns:
            List[Tuple[str, int, int]]: [(句子文本, 开始字符位置, 结束字符位置), ...]
        """
        self._init_model()
        
        if self.nlp is None:
            # 回退到标点分割
            return self._split_by_punctuation(text)
        
        doc = self.nlp(text)
        
        sentences = []
        for sent in doc.sents:
            sent_text = sent.text.strip()
            if sent_text:
                sentences.append((
                    sent_text,
                    sent.start_char,
                    sent.end_char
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
        
        # 分割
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
                    # 词完全在当前句子内
                    sent_words.append(word)
                    word_idx += 1
                    char_idx = word_end
                elif word_start < end_char:
                    # 词跨越句子边界（罕见情况）
                    sent_words.append(word)
                    word_idx += 1
                    char_idx = word_end
                    break
                else:
                    break
            
            if sent_words:
                result.append((sent_words, sent_text))
        
        # 处理剩余词
        if word_idx < len(words):
            remaining_words = words[word_idx:]
            remaining_text = join_words(remaining_words)
            result.append((remaining_words, remaining_text))
        
        return result
    
    def _split_by_punctuation(self, text: str) -> List[Tuple[str, int, int]]:
        """
        回退方案：按标点分割
        
        支持中英文标点
        """
        # 句子结束标点
        pattern = r'([.!?。！？]+)'
        
        parts = re.split(pattern, text)
        
        sentences = []
        current_text = ""
        current_start = 0
        
        for part in parts:
            if not part:
                continue
            
            current_text += part
            
            # 检查是否句子结束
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
        
        # 处理剩余
        if current_text.strip():
            sentences.append((
                current_text.strip(),
                current_start,
                current_start + len(current_text.strip())
            ))
        
        return sentences
    
    def get_sentence_boundaries(self, text: str) -> List[int]:
        """
        获取句子边界位置（字符位置）
        
        Returns:
            List[int]: 每个句子的结束位置（字符索引）
        """
        sentences = self.split_text(text)
        return [end for _, _, end in sentences]


class SimpleSentenceSplitter:
    """
    简单句子分割器
    
    仅使用标点符号，不依赖 NLP 库
    """
    
    # 句子结束标点
    SENTENCE_END = '.!?。！？'
    
    def split_text(self, text: str) -> List[Tuple[str, int, int]]:
        """按标点分割"""
        sentences = []
        current_start = 0
        current_text = ""
        
        for i, char in enumerate(text):
            current_text += char
            
            if char in self.SENTENCE_END:
                sent_text = current_text.strip()
                if sent_text:
                    sentences.append((
                        sent_text,
                        current_start,
                        i + 1
                    ))
                current_start = i + 1
                current_text = ""
        
        # 处理剩余
        if current_text.strip():
            sentences.append((
                current_text.strip(),
                current_start,
                len(text)
            ))
        
        return sentences
    
    def get_sentence_boundaries(self, text: str) -> List[int]:
        """获取句子边界"""
        sentences = self.split_text(text)
        return [end for _, _, end in sentences]
