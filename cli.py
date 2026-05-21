"""
命令行接口
"""
import argparse
import logging
import sys
from pathlib import Path

from .types import Config
from .pipeline import SemanticSubtitleProcessor, create_processor


def setup_logging(verbose: bool = False):
    """设置日志"""
    level = logging.DEBUG if verbose else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description='语义字幕生成器 - 多模态语义分割字幕生成工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 基本用法
  semantic-subtitle audio.mp3
  
  # 带翻译
  semantic-subtitle audio.mp3 --translate --target-lang 英文
  
  # 指定输出路径
  semantic-subtitle audio.mp3 -o output.srt
  
  # 自定义 LLM
  semantic-subtitle audio.mp3 --llm-url http://localhost:8000/v1 --llm-model Qwen2.5-7B
  
  # 禁用某些分割方法
  semantic-subtitle audio.mp3 --no-pause --no-llm
'''
    )
    
    # 必需参数
    parser.add_argument(
        'input',
        help='输入音频/视频文件'
    )
    
    # 输出选项
    parser.add_argument(
        '-o', '--output',
        help='输出文件路径（默认与输入同目录）'
    )
    
    parser.add_argument(
        '--format',
        choices=['srt', 'vtt', 'txt'],
        default='srt',
        help='输出格式（默认: srt）'
    )
    
    # 翻译选项
    parser.add_argument(
        '--translate',
        action='store_true',
        help='启用翻译'
    )
    
    parser.add_argument(
        '--target-lang',
        default='简体中文',
        help='目标语言（默认: 简体中文）'
    )
    
    parser.add_argument(
        '--dual',
        action='store_true',
        help='输出双语字幕（原文+翻译）'
    )
    
    # 分割选项
    parser.add_argument(
        '--no-pause',
        action='store_true',
        help='禁用音频停顿检测'
    )
    
    parser.add_argument(
        '--no-nlp',
        action='store_true',
        help='禁用 NLP 分句'
    )
    
    parser.add_argument(
        '--no-llm',
        action='store_true',
        help='禁用 LLM 分割'
    )
    
    # LLM 配置
    parser.add_argument(
        '--llm-url',
        default='http://localhost:11434/v1',
        help='LLM API 地址（默认: http://localhost:11434/v1）'
    )
    
    parser.add_argument(
        '--llm-model',
        default='qwen2.5:7b',
        help='LLM 模型名（默认: qwen2.5:7b）'
    )
    
    parser.add_argument(
        '--llm-api-key',
        default='sk-dummy',
        help='LLM API Key（本地部署通常不需要）'
    )
    
    # ASR 配置
    parser.add_argument(
        '--asr-device',
        choices=['cuda', 'cpu'],
        default='cuda',
        help='ASR 设备（默认: cuda）'
    )
    
    parser.add_argument(
        '--use-whisper',
        action='store_true',
        help='使用 faster-whisper 而非 FunASR'
    )
    
    # 其他选项
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='详细输出'
    )
    
    parser.add_argument(
        '--max-chars',
        type=int,
        default=42,
        help='每条字幕最大字符数（默认: 42）'
    )
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging(args.verbose)
    
    # 检查输入文件
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"错误: 输入文件不存在: {args.input}")
        sys.exit(1)
    
    # 创建配置
    config = Config(
        llm_base_url=args.llm_url,
        llm_model=args.llm_model,
        llm_api_key=args.llm_api_key,
        asr_device=args.asr_device,
        max_chars_per_segment=args.max_chars,
    )
    
    # 创建处理器
    processor = SemanticSubtitleProcessor(config)
    
    # 处理
    try:
        segments = processor.process(
            audio_path=str(input_path),
            output_path=args.output,
            translate=args.translate,
            target_lang=args.target_lang,
            use_pause=not args.no_pause,
            use_nlp=not args.no_nlp,
            use_llm=not args.no_llm,
            dual_language=args.dual,
            verbose=True
        )
        
        # 打印摘要
        print(f"\n生成字幕摘要:")
        print(f"  片段数: {len(segments)}")
        
        if segments:
            total_chars = sum(len(s.text) for s in segments)
            avg_duration = sum(s.duration_ms for s in segments) / len(segments)
            
            print(f"  总字符: {total_chars}")
            print(f"  平均时长: {avg_duration:.0f}ms")
            
            if args.translate:
                translated = sum(1 for s in segments if s.translation)
                print(f"  已翻译: {translated}/{len(segments)}")
        
    except KeyboardInterrupt:
        print("\n用户中断")
        sys.exit(1)
    
    except Exception as e:
        print(f"\n错误: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
