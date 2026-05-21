"""
语义字幕生成器 - GUI 界面

使用 tkinter（Python 内置），无需额外依赖
"""
import sys
import os
import logging
import threading
import queue
import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext, messagebox
from pathlib import Path

# 确保能导入项目模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from semantic_subtitle.types import Config
from semantic_subtitle.pipeline import SemanticSubtitleProcessor


class _GUILogHandler(logging.Handler):
    """Redirect Python logging to GUI log area"""
    
    def __init__(self, log_func):
        super().__init__()
        self.log_func = log_func
    
    def emit(self, record):
        msg = self.format(record)
        level = record.levelname
        self.log_func(msg, level)


class SemanticSubtitleGUI:
    """主窗口"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("语义字幕生成器")
        self.root.geometry("700x600")
        self.root.minsize(600, 500)
        
        # 任务队列
        self.task_queue = queue.Queue()
        self.is_processing = False
        
        # 创建界面
        self._create_widgets()
        self._create_layout()
        
        # 启动任务处理线程
        self._start_worker()
    
    def _create_widgets(self):
        """创建所有控件"""
        
        # ===== 文件选择区 =====
        file_frame = ttk.LabelFrame(self.root, text="输入文件", padding=10)
        
        self.file_path_var = tk.StringVar()
        self.file_entry = ttk.Entry(file_frame, textvariable=self.file_path_var, width=50)
        self.file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.browse_btn = ttk.Button(file_frame, text="浏览", command=self._browse_file)
        self.browse_btn.pack(side=tk.LEFT)
        
        self.file_frame = file_frame
        
        # ===== 选项区 =====
        options_frame = ttk.LabelFrame(self.root, text="选项", padding=10)
        
        # 翻译
        self.translate_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(options_frame, text="启用翻译", variable=self.translate_var).grid(
            row=0, column=0, sticky='w', pady=2)
        
        # 双语输出
        self.dual_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(options_frame, text="双语输出（原文+翻译）", variable=self.dual_var).grid(
            row=0, column=1, sticky='w', pady=2, padx=20)
        
        # 目标语言
        ttk.Label(options_frame, text="目标语言:").grid(row=1, column=0, sticky='w', pady=2)
        self.target_lang_var = tk.StringVar(value="简体中文")
        lang_combo = ttk.Combobox(options_frame, textvariable=self.target_lang_var, width=15,
                                   values=["简体中文", "英文", "日文", "韩文", "法文", "德文"])
        lang_combo.grid(row=1, column=1, sticky='w', pady=2, padx=20)
        
        # 分割方法
        ttk.Label(options_frame, text="分割方法:").grid(row=2, column=0, sticky='w', pady=2)
        self.pause_var = tk.BooleanVar(value=True)
        self.nlp_var = tk.BooleanVar(value=True)
        self.llm_var = tk.BooleanVar(value=True)
        
        methods_frame = ttk.Frame(options_frame)
        methods_frame.grid(row=2, column=1, sticky='w', pady=2, padx=20)
        ttk.Checkbutton(methods_frame, text="音频停顿", variable=self.pause_var).pack(side=tk.LEFT)
        ttk.Checkbutton(methods_frame, text="NLP", variable=self.nlp_var).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(methods_frame, text="LLM", variable=self.llm_var).pack(side=tk.LEFT)
        
        # ASR 设备
        ttk.Label(options_frame, text="ASR 设备:").grid(row=3, column=0, sticky='w', pady=2)
        self.device_var = tk.StringVar(value="cuda")
        device_combo = ttk.Combobox(options_frame, textvariable=self.device_var, width=15,
                                    values=["cuda", "cpu"], state="readonly")
        device_combo.grid(row=3, column=1, sticky='w', pady=2, padx=20)
        
        # 最大字符数
        ttk.Label(options_frame, text="每条最大字符:").grid(row=4, column=0, sticky='w', pady=2)
        self.max_chars_var = tk.IntVar(value=42)
        ttk.Spinbox(options_frame, from_=10, to=100, textvariable=self.max_chars_var, width=5).grid(
            row=4, column=1, sticky='w', pady=2, padx=20)
        
        # 最大时长（秒）
        ttk.Label(options_frame, text="每条最大时长(秒):").grid(row=5, column=0, sticky='w', pady=2)
        self.max_duration_var = tk.IntVar(value=5)
        ttk.Spinbox(options_frame, from_=2, to=15, textvariable=self.max_duration_var, width=5).grid(
            row=5, column=1, sticky='w', pady=2, padx=20)
        
        # LLM 模型选择
        ttk.Label(options_frame, text="LLM 模型:").grid(row=6, column=0, sticky='w', pady=2)
        self.llm_model_var = tk.StringVar(value="qwen2.5:7b")
        llm_combo = ttk.Combobox(options_frame, textvariable=self.llm_model_var, width=15,
                                  values=["qwen2.5:7b", "qwen2.5:14b"], state="readonly")
        llm_combo.grid(row=6, column=1, sticky='w', pady=2, padx=20)
        
        self.options_frame = options_frame
        
        # ===== 输出文件区 =====
        output_frame = ttk.LabelFrame(self.root, text="输出文件", padding=10)
        
        self.output_path_var = tk.StringVar()
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_path_var, width=50)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.output_browse_btn = ttk.Button(output_frame, text="浏览", command=self._browse_output)
        self.output_browse_btn.pack(side=tk.LEFT)
        
        self.output_frame = output_frame
        
        # ===== 操作按钮 =====
        btn_frame = ttk.Frame(self.root, padding=10)
        
        self.process_btn = ttk.Button(btn_frame, text="▶ 开始处理", command=self._start_process)
        self.process_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(btn_frame, text="■ 停止", command=self._stop_process, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.open_btn = ttk.Button(btn_frame, text="📁 打开输出文件", command=self._open_output, state=tk.DISABLED)
        self.open_btn.pack(side=tk.LEFT, padx=5)
        
        self.btn_frame = btn_frame
        
        # ===== 进度条 =====
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress_var, mode='indeterminate')
        
        # ===== 日志区 =====
        log_frame = ttk.LabelFrame(self.root, text="日志", padding=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, state=tk.DISABLED, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 配置日志颜色
        self.log_text.tag_config("INFO", foreground="black")
        self.log_text.tag_config("WARNING", foreground="orange")
        self.log_text.tag_config("ERROR", foreground="red")
        self.log_text.tag_config("SUCCESS", foreground="green")
        
        self.log_frame = log_frame
        
        # ===== 状态栏 =====
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _create_layout(self):
        """布局"""
        self.file_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
        self.output_frame.pack(fill=tk.X, padx=10, pady=5)
        self.options_frame.pack(fill=tk.X, padx=10, pady=5)
        self.btn_frame.pack(fill=tk.X, padx=10, pady=5)
        self.progress_bar.pack(fill=tk.X, padx=10, pady=5)
        self.log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 10))
    
    def _browse_file(self):
        """浏览输入文件"""
        path = filedialog.askopenfilename(
            title="选择音频/视频文件",
            filetypes=[
                ("音频文件", "*.mp3 *.wav *.flac *.m4a *.ogg *.wma"),
                ("视频文件", "*.mp4 *.mkv *.avi *.mov *.wmv"),
                ("所有文件", "*.*")
            ]
        )
        if path:
            self.file_path_var.set(path)
            # 自动设置输出路径
            if not self.output_path_var.get():
                self.output_path_var.set(str(Path(path).with_suffix('.srt')))
    
    def _browse_output(self):
        """浏览输出文件路径"""
        path = filedialog.asksaveasfilename(
            title="选择输出文件路径",
            defaultextension=".srt",
            filetypes=[
                ("SRT 字幕", "*.srt"),
                ("VTT 字幕", "*.vtt"),
                ("所有文件", "*.*")
            ]
        )
        if path:
            self.output_path_var.set(path)
    
    def _start_process(self):
        """开始处理"""
        audio_path = self.file_path_var.get()
        if not audio_path:
            messagebox.showwarning("提示", "请先选择音频文件")
            return
        
        if not os.path.exists(audio_path):
            messagebox.showerror("错误", f"文件不存在: {audio_path}")
            return
        
        self.is_processing = True
        self.process_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.open_btn.config(state=tk.DISABLED)
        self.progress_bar.start(10)
        
        # 输出路径
        output_path = self.output_path_var.get().strip()
        if not output_path:
            output_path = str(Path(audio_path).with_suffix('.srt'))
        self.output_path = output_path
        
        # 准备配置
        config = Config(
            asr_device=self.device_var.get(),
            max_chars_per_segment=self.max_chars_var.get(),
            max_segment_duration_ms=self.max_duration_var.get() * 1000,
            llm_model=self.llm_model_var.get(),
        )
        
        # 放入任务队列
        self.task_queue.put({
            'audio_path': audio_path,
            'output_path': self.output_path,
            'translate': self.translate_var.get(),
            'target_lang': self.target_lang_var.get(),
            'dual_language': self.dual_var.get(),
            'use_pause': self.pause_var.get(),
            'use_nlp': self.nlp_var.get(),
            'use_llm': self.llm_var.get(),
            'config': config,
        })
    
    def _stop_process(self):
        """停止处理"""
        self.is_processing = False
        self.task_queue.put(None)  # 发送停止信号
    
    def _open_output(self):
        """打开输出文件"""
        if hasattr(self, 'output_path') and os.path.exists(self.output_path):
            os.startfile(self.output_path)
    
    def _start_worker(self):
        """启动工作线程"""
        worker = threading.Thread(target=self._worker_loop, daemon=True)
        worker.start()
    
    def _worker_loop(self):
        """工作线程主循环"""
        processor = None
        
        while True:
            task = self.task_queue.get()
            
            if task is None:
                self._update_status("已停止")
                break
            
            if not self.is_processing:
                break
            
            try:
                # Setup logging handler to redirect logs to GUI
                log_handler = _GUILogHandler(self._log)
                logging.getLogger('semantic_subtitle').addHandler(log_handler)
                
                self._update_status("正在处理...")
                
                if processor is None:
                    processor = SemanticSubtitleProcessor(task['config'])
                
                # Define progress callback
                def on_progress(msg, level="INFO"):
                    # Strip ANSI and formatting
                    msg = msg.strip()
                    if not msg or msg.startswith('='):
                        return
                    # Map to status bar for key steps
                    if '[1/4]' in msg:
                        self._update_status("Step 1/4: ASR 语音识别...")
                    elif '[2/4]' in msg:
                        self._update_status("Step 2/4: 多模态语义分割...")
                    elif '[3/4]' in msg:
                        self._update_status("Step 3/4: 翻译...")
                    elif '[4/4]' in msg:
                        self._update_status("Step 4/4: 导出字幕...")
                    elif 'Done' in msg or '完成' in msg:
                        self._update_status("处理完成!")
                    self._log(msg, level)
                
                segments = processor.process(
                    audio_path=task['audio_path'],
                    output_path=task['output_path'],
                    translate=task['translate'],
                    target_lang=task['target_lang'],
                    use_pause=task['use_pause'],
                    use_nlp=task['use_nlp'],
                    use_llm=task['use_llm'],
                    dual_language=task['dual_language'],
                    verbose=True,
                    progress_callback=on_progress
                )
                
                if self.is_processing:
                    self._log(f"处理完成！共 {len(segments)} 条字幕", "SUCCESS")
                    self._log(f"输出文件: {task['output_path']}", "SUCCESS")
                    self._update_status(f"完成 - {len(segments)} 条字幕")
                    self.root.after(0, lambda: self.open_btn.config(state=tk.NORMAL))
            
            except Exception as e:
                self._log(f"错误: {e}", "ERROR")
                self._update_status("处理失败")
            
            finally:
                logging.getLogger('semantic_subtitle').removeHandler(log_handler)
                self.root.after(0, self._reset_ui)
    
    def _reset_ui(self):
        """重置 UI 状态"""
        self.progress_bar.stop()
        self.progress_var.set(0)
        self.process_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.is_processing = False
    
    def _log(self, message, level="INFO"):
        """添加日志"""
        def _append():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, message + "\n", level)
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        
        self.root.after(0, _append)
    
    def _update_status(self, text):
        """更新状态栏"""
        self.root.after(0, lambda: self.status_var.set(text))


def main():
    root = tk.Tk()
    
    # 设置主题
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except:
        pass
    
    app = SemanticSubtitleGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
