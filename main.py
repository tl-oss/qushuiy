import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import sys
import os
from pathlib import Path

from watermark_remover import WatermarkRemover, find_images


class WatermarkRemoverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图片水印去除工具")
        self.root.geometry("650x550")
        self.root.minsize(600, 500)

        self.folder_path = tk.StringVar()
        self.is_processing = False
        self.stop_requested = False
        self.process_queue = queue.Queue()
        self.remover = WatermarkRemover(threshold=230, corner_ratio=0.25)

        self._setup_style()
        self._setup_ui()
        self._process_queue_events()

    def _setup_style(self):
        style = ttk.Style()

        if sys.platform == 'darwin':
            style.theme_use('clam')
            bg_color = '#f5f5f7'
            card_color = '#ffffff'
            text_color = '#1d1d1f'
            accent_color = '#007aff'
            warning_bg = '#fff3cd'
            warning_border = '#ffc107'
        else:
            style.theme_use('clam')
            bg_color = '#f0f0f0'
            card_color = '#ffffff'
            text_color = '#000000'
            accent_color = '#0078d7'
            warning_bg = '#fff3cd'
            warning_border = '#ffc107'

        self.root.configure(bg=bg_color)

        style.configure('TFrame', background=bg_color)
        style.configure('Card.TFrame', background=card_color, relief='flat')
        style.configure('TLabel', background=bg_color, foreground=text_color, font=('Segoe UI', 10))
        style.configure('Card.TLabel', background=card_color, foreground=text_color, font=('Segoe UI', 10))
        style.configure('Title.TLabel', background=bg_color, foreground=text_color,
                        font=('Segoe UI', 16, 'bold'))
        style.configure('Warning.TLabel', background=warning_bg, foreground='#856404',
                        font=('Segoe UI', 10, 'bold'))
        style.configure('Status.TLabel', background=bg_color, foreground=text_color,
                        font=('Segoe UI', 10))
        style.configure('Success.TLabel', background=bg_color, foreground='#28a745',
                        font=('Segoe UI', 10, 'bold'))
        style.configure('Error.TLabel', background=bg_color, foreground='#dc3545',
                        font=('Segoe UI', 10, 'bold'))

        style.configure('TButton', font=('Segoe UI', 10), padding=8)
        style.map('TButton',
                  background=[('active', accent_color), ('pressed', accent_color)],
                  foreground=[('active', 'white'), ('pressed', 'white')])

        style.configure('Accent.TButton', background=accent_color, foreground='white',
                        font=('Segoe UI', 11, 'bold'), padding=10)
        style.map('Accent.TButton',
                  background=[('active', '#0056b3'), ('pressed', '#004085'),
                              ('disabled', '#6c757d')],
                  foreground=[('disabled', 'white')])

        style.configure('TEntry', font=('Segoe UI', 10), padding=6)
        style.configure('Horizontal.TProgressbar', troughcolor=bg_color,
                        background=accent_color, thickness=20)

        self.bg_color = bg_color
        self.card_color = card_color
        self.warning_bg = warning_bg
        self.warning_border = warning_border
        self.accent_color = accent_color

    def _setup_ui(self):
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill='both', expand=True)

        title = ttk.Label(main_frame, text="批量图片水印去除工具", style='Title.TLabel')
        title.pack(anchor='w', pady=(0, 15))

        self._create_warning_card(main_frame)

        folder_frame = ttk.Frame(main_frame)
        folder_frame.pack(fill='x', pady=(0, 15))

        ttk.Label(folder_frame, text="选择文件夹：").pack(anchor='w', pady=(0, 5))

        path_frame = ttk.Frame(folder_frame)
        path_frame.pack(fill='x')

        self.path_entry = ttk.Entry(path_frame, textvariable=self.folder_path)
        self.path_entry.pack(side='left', fill='x', expand=True, padx=(0, 8))

        browse_btn = ttk.Button(path_frame, text="浏览...", command=self._browse_folder)
        browse_btn.pack(side='right')

        options_frame = ttk.LabelFrame(main_frame, text="处理选项", padding=10)
        options_frame.pack(fill='x', pady=(0, 15))

        threshold_frame = ttk.Frame(options_frame)
        threshold_frame.pack(fill='x', pady=5)

        ttk.Label(threshold_frame, text="检测灵敏度（值越小检测越强）：", style='Card.TLabel').pack(side='left')

        self.threshold_var = tk.IntVar(value=230)
        threshold_scale = ttk.Scale(threshold_frame, from_=200, to=250,
                                    variable=self.threshold_var,
                                    command=self._on_threshold_change,
                                    length=150)
        threshold_scale.pack(side='left', padx=10)

        self.threshold_label = ttk.Label(threshold_frame, text="230", style='Card.TLabel', width=5)
        self.threshold_label.pack(side='left')

        region_frame = ttk.Frame(options_frame)
        region_frame.pack(fill='x', pady=5)

        ttk.Label(region_frame, text="右下角检测区域比例：", style='Card.TLabel').pack(side='left')

        self.ratio_var = tk.DoubleVar(value=0.25)
        ratio_scale = ttk.Scale(region_frame, from_=0.1, to=0.5,
                                variable=self.ratio_var,
                                command=self._on_ratio_change,
                                length=150)
        ratio_scale.pack(side='left', padx=10)

        self.ratio_label = ttk.Label(region_frame, text="25%", style='Card.TLabel', width=5)
        self.ratio_label.pack(side='left')

        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill='x', pady=(0, 10))

        self.progress = ttk.Progressbar(progress_frame, style='Horizontal.TProgressbar',
                                        mode='determinate')
        self.progress.pack(fill='x', pady=(0, 5))

        self.status_label = ttk.Label(main_frame, text="就绪", style='Status.TLabel')
        self.status_label.pack(anchor='w', pady=(0, 5))

        self.file_count_label = ttk.Label(main_frame, text="", style='Status.TLabel')
        self.file_count_label.pack(anchor='w', pady=(0, 10))

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=(5, 0))

        self.start_btn = ttk.Button(button_frame, text="开始处理",
                                    style='Accent.TButton',
                                    command=self._start_processing,
                                    width=15)
        self.start_btn.pack(side='left')

        self.stop_btn = ttk.Button(button_frame, text="停止",
                                   command=self._stop_processing,
                                   width=10,
                                   state='disabled')
        self.stop_btn.pack(side='left', padx=10)

        log_frame = ttk.LabelFrame(main_frame, text="处理日志", padding=5)
        log_frame.pack(fill='both', expand=True, pady=(10, 0))

        self.log_text = tk.Text(log_frame, height=8, font=('Consolas', 9),
                                bg='#1e1e1e', fg='#d4d4d4',
                                insertbackground='white',
                                relief='flat', wrap='word')
        self.log_text.pack(side='left', fill='both', expand=True)

        log_scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        log_scroll.pack(side='right', fill='y')
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.configure(state='disabled')

    def _create_warning_card(self, parent):
        warning_container = ttk.Frame(parent, style='Card.TFrame')
        warning_container.pack(fill='x', pady=(0, 15))

        border_frame = tk.Frame(warning_container, bg=self.warning_border, bd=1)
        border_frame.pack(fill='both', expand=True, padx=1, pady=1)

        warning_inner = tk.Frame(border_frame, bg=self.warning_bg)
        warning_inner.pack(fill='both', expand=True, padx=1, pady=1)

        icon_label = tk.Label(warning_inner, text="⚠️", bg=self.warning_bg,
                              font=('Segoe UI', 20))
        icon_label.pack(side='left', padx=(15, 10), pady=10)

        text_frame = tk.Frame(warning_inner, bg=self.warning_bg)
        text_frame.pack(side='left', fill='x', expand=True, pady=10, padx=(0, 15))

        title_label = tk.Label(text_frame, text="重要提示 - 请先备份您的文件！",
                               bg=self.warning_bg, fg='#856404',
                               font=('Segoe UI', 11, 'bold'),
                               anchor='w')
        title_label.pack(fill='x')

        desc_label = tk.Label(text_frame,
                              text="本程序将直接替换原始图片文件。\n"
                                   "处理前请务必先备份重要图片到其他文件夹，\n"
                                   "以防止数据丢失或处理效果不满意。",
                              bg=self.warning_bg, fg='#856404',
                              font=('Segoe UI', 10),
                              justify='left',
                              anchor='w')
        desc_label.pack(fill='x', pady=(3, 0))

    def _on_threshold_change(self, value):
        self.threshold_label.configure(text=str(int(float(value))))

    def _on_ratio_change(self, value):
        self.ratio_label.configure(text=f"{int(float(value) * 100)}%")

    def _browse_folder(self):
        folder = filedialog.askdirectory(title="选择包含图片的文件夹")
        if folder:
            self.folder_path.set(folder)
            images = find_images(folder)
            self.file_count_label.configure(text=f"找到 {len(images)} 张图片（包含子文件夹）")

    def _log(self, message, level='info'):
        self.process_queue.put(('log', message, level))

    def _update_status(self, message, style='Status.TLabel'):
        self.process_queue.put(('status', message, style))

    def _update_progress(self, value):
        self.process_queue.put(('progress', value, None))

    def _process_queue_events(self):
        try:
            while True:
                event, data, extra = self.process_queue.get_nowait()
                if event == 'log':
                    self.log_text.configure(state='normal')
                    if extra == 'success':
                        tag = 'success'
                        self.log_text.tag_config(tag, foreground='#28a745')
                    elif extra == 'error':
                        tag = 'error'
                        self.log_text.tag_config(tag, foreground='#dc3545')
                    elif extra == 'warning':
                        tag = 'warning'
                        self.log_text.tag_config(tag, foreground='#ffc107')
                    else:
                        tag = 'info'
                        self.log_text.tag_config(tag, foreground='#d4d4d4')

                    self.log_text.insert('end', data + '\n', tag)
                    self.log_text.see('end')
                    self.log_text.configure(state='disabled')
                elif event == 'status':
                    self.status_label.configure(text=data, style=extra)
                elif event == 'progress':
                    self.progress['value'] = data
        except queue.Empty:
            pass

        self.root.after(100, self._process_queue_events)

    def _start_processing(self):
        folder = self.folder_path.get().strip()
        if not folder:
            messagebox.showwarning("提示", "请先选择一个文件夹")
            return

        if not os.path.isdir(folder):
            messagebox.showerror("错误", "文件夹路径无效")
            return

        images = find_images(folder)
        if not images:
            messagebox.showinfo("提示", "该文件夹中没有找到支持的图片文件\n\n"
                                        "支持格式：.jpg, .jpeg, .png, .webp")
            return

        confirm = messagebox.askyesno("确认操作",
                                      f"即将处理 {len(images)} 张图片。\n\n"
                                      "⚠️ 警告：所有图片将被直接替换！\n"
                                      "请确保已备份重要文件。\n\n"
                                      "是否继续？",
                                      icon='warning')
        if not confirm:
            return

        self.remover.threshold = self.threshold_var.get()
        self.remover.corner_ratio = self.ratio_var.get()

        self.is_processing = True
        self.stop_requested = False
        self.start_btn.configure(state='disabled')
        self.stop_btn.configure(state='normal')
        self.path_entry.configure(state='disabled')
        self.progress['maximum'] = len(images)
        self.progress['value'] = 0

        self.log_text.configure(state='normal')
        self.log_text.delete('1.0', 'end')
        self.log_text.configure(state='disabled')

        self._log(f"开始处理文件夹: {folder}", 'info')
        self._log(f"共找到 {len(images)} 张图片", 'info')
        self._log(f"检测阈值: {self.remover.threshold}", 'info')
        self._log(f"检测区域: {int(self.remover.corner_ratio * 100)}%", 'info')
        self._log("-" * 50, 'info')

        thread = threading.Thread(target=self._process_images, args=(images,), daemon=True)
        thread.start()

    def _stop_processing(self):
        if self.is_processing:
            self.stop_requested = True
            self._update_status("正在停止...", 'Warning.TLabel')
            self._log("收到停止请求，正在结束当前处理...", 'warning')

    def _process_images(self, images):
        success_count = 0
        error_count = 0
        total = len(images)

        for i, image_path in enumerate(images, 1):
            if self.stop_requested:
                break

            rel_path = str(image_path)
            self._update_status(f"处理中 ({i}/{total}): {image_path.name}")

            success, msg = self.remover.remove_watermark(image_path)

            if success:
                success_count += 1
                self._log(f"✓ [{i}/{total}] {image_path.name} - 处理成功", 'success')
            else:
                error_count += 1
                self._log(f"✗ [{i}/{total}] {image_path.name} - 错误: {msg}", 'error')

            self._update_progress(i)

        self.is_processing = False
        self.stop_requested = False

        self.root.after(0, self._on_processing_complete, success_count, error_count, total)

    def _on_processing_complete(self, success_count, error_count, total):
        self.start_btn.configure(state='normal')
        self.stop_btn.configure(state='disabled')
        self.path_entry.configure(state='normal')

        self._log("-" * 50, 'info')
        self._log(f"处理完成！总计: {total}，成功: {success_count}，失败: {error_count}",
                  'success' if error_count == 0 else 'warning')

        if error_count > 0:
            self._update_status(f"处理完成 - {success_count} 成功, {error_count} 失败", 'Error.TLabel')
        else:
            self._update_status(f"处理完成 - 全部 {success_count} 张图片处理成功", 'Success.TLabel')

        messagebox.showinfo("处理完成",
                            f"共处理 {total} 张图片\n"
                            f"成功: {success_count}\n"
                            f"失败: {error_count}")


def main():
    root = tk.Tk()
    app = WatermarkRemoverApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
