# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import re
import os
import sys
import time
import logging
import queue
import threading
import json

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('md_viewer.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ModernScrollbar(tk.Canvas):
    """自定义圆角滚动条"""
    def __init__(self, parent, orient='vertical', command=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.orient = orient
        self.command = command
        self.thumb_start = 0
        self.thumb_end = 0.3
        self.is_dragging = False
        
        # 颜色配置
        self.colors = {
            'bg': '#2a2a3a',
            'thumb': '#4a4a5a', 
            'thumb_hover': '#5a5a6a',
            'thumb_active': '#6a6a7a'
        }
        self.current_thumb_color = self.colors['thumb']
        
        # 滚动条尺寸 - 添加边框让滑轨更明显
        if orient == 'vertical':
            self.config(width=10, height=0,
                       highlightthickness=0, bd=0,
                       insertwidth=0)
        else:
            self.config(width=0, height=10,
                       highlightthickness=0, bd=0,
                       insertwidth=0)
        
        self.bind('<Configure>', self._draw)
        self.bind('<Button-1>', self._on_click)
        self.bind('<B1-Motion>', self._on_drag)
        self.bind('<ButtonRelease-1>', self._on_release)
        
        # 鼠标悬停检测
        self.bind('<Enter>', lambda e: self._on_hover(True))
        self.bind('<Leave>', lambda e: self._on_hover(False))
        
        self._thumb_item = None
        self._draw()

    def _get_thumb_color(self):
        if self.is_dragging:
            return self.colors['thumb_active']
        return self.current_thumb_color

    def _draw(self, event=None):
        self.delete('all')
        width = self.winfo_width() or 10
        height = self.winfo_height() or 100
        
        if self.orient == 'vertical':
            thumb_h = max(30, height * (self.thumb_end - self.thumb_start))
            thumb_y = height * self.thumb_start
            x = 2  # 左边距
            # 绘制圆角矩形
            self._draw_rounded_rect(x, thumb_y, x + 6, thumb_y + thumb_h, 
                                   radius=3, color=self._get_thumb_color())
        else:
            thumb_w = max(30, width * (self.thumb_end - self.thumb_start))
            thumb_x = width * self.thumb_start
            y = 2  # 上边距
            self._draw_rounded_rect(thumb_x, y, thumb_x + thumb_w, y + 6,
                                   radius=3, color=self._get_thumb_color())

    def _draw_rounded_rect(self, x1, y1, x2, y2, radius, color):
        """绘制圆角矩形"""
        self.create_arc(x1, y1, x1 + radius*2, y1 + radius*2, 
                       start=90, extent=90, fill=color, outline='')
        self.create_arc(x2 - radius*2, y1, x2, y1 + radius*2,
                       start=0, extent=90, fill=color, outline='')
        self.create_arc(x1, y2 - radius*2, x1 + radius*2, y2,
                       start=180, extent=90, fill=color, outline='')
        self.create_arc(x2 - radius*2, y2 - radius*2, x2, y2,
                       start=270, extent=90, fill=color, outline='')
        self.create_rectangle(x1 + radius, y1, x2 - radius, y2, fill=color, outline='')
        self.create_rectangle(x1, y1 + radius, x2, y2 - radius, fill=color, outline='')

    def _on_hover(self, entering):
        self.current_thumb_color = self.colors['thumb_hover'] if entering else self.colors['thumb']
        self._draw()

    def _on_click(self, event):
        self.is_dragging = True
        self._scroll(event)

    def _on_drag(self, event):
        if self.is_dragging:
            self._scroll(event)

    def _on_release(self, event):
        self.is_dragging = False
        self._draw()

    def _scroll(self, event):
        height = self.winfo_height() if self.orient == 'vertical' else self.winfo_width()
        if height <= 0:
            return
        pos = event.y if self.orient == 'vertical' else event.x
        ratio = max(0, min(1, pos / height))
        if self.command:
            self.command('scroll', int(ratio * 100), 'units')

    def set(self, first, last):
        """更新滚动条位置 - first和last可能是字符串"""
        self.thumb_start = float(first)
        self.thumb_end = float(last)
        self._draw()

    def update_colors(self, colors):
        """更新颜色主题"""
        self.colors.update(colors)  # 合并而非替换
        self.current_thumb_color = colors.get('thumb', self.colors['thumb'])
        self.configure(bg=colors.get('trough', '#1a1a2a'))
        self._draw()


class MarkdownParser:
    """MD 文件解析器"""

    def __init__(self):
        pass

    def parse_file(self, filepath: str) -> tuple:
        logger.info(f"开始解析文件: {filepath}")
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        total_lines = len(lines)
        logger.info(f"文件加载完成，总行数: {total_lines}")

        blocks = []
        current_type = None
        current_content = []
        current_start = 0

        i = 0
        while i < total_lines:
            line = lines[i]
            line_stripped = line.strip()
            line_lower = line_stripped.lower()

            if line_stripped == '---':
                if current_type and current_content:
                    blocks.append({
                        'type': current_type,
                        'content': ''.join(current_content).strip(),
                        'start_line': current_start + 1,
                        'end_line': i
                    })
                    current_content = []
                    current_type = None
                i += 1
                continue

            if line_stripped == '**User**' or line_stripped == '**user**':
                if current_type and current_content:
                    blocks.append({
                        'type': current_type,
                        'content': ''.join(current_content).strip(),
                        'start_line': current_start + 1,
                        'end_line': i
                    })
                current_type = 'user'
                current_content = []
                current_start = i
                i += 1
                continue

            if line_stripped == '**CodeBuddy**' or line_stripped == '**codebuddy**':
                if current_type and current_content:
                    blocks.append({
                        'type': current_type,
                        'content': ''.join(current_content).strip(),
                        'start_line': current_start + 1,
                        'end_line': i
                    })
                current_type = 'assistant'
                current_content = []
                current_start = i
                i += 1
                continue

            if current_type:
                if '<think>' in line_lower:
                    j = i + 1
                    while j < total_lines and '</think>' not in lines[j].lower():
                        j += 1
                    i = j + 1
                    continue
                if '</think>' in line_lower:
                    i += 1
                    continue
                if '🔧 **tool call**' in line_lower:
                    j = i + 1
                    while j < total_lines and lines[j].strip() != '---':
                        j += 1
                    i = j + 1
                    continue
                if line_stripped.startswith('<') and line_stripped.endswith('>') and \
                   line_stripped not in ['</user_query>', '</additional_data>']:
                    i += 1
                    continue
                current_content.append(line)
            i += 1

        if current_type and current_content:
            blocks.append({
                'type': current_type,
                'content': ''.join(current_content).strip(),
                'start_line': current_start + 1,
                'end_line': total_lines
            })

        merged = []
        for b in blocks:
            if merged and merged[-1]['type'] == b['type']:
                merged[-1]['content'] += '\n\n---\n\n' + b['content']
                merged[-1]['end_line'] = b['end_line']
            else:
                merged.append(b)

        logger.info(f"解析完成，得到 {len(merged)} 个块")
        return merged, lines


class ModernChatViewer(tk.Tk):
    """MD 对话查看器"""

    # 深色主题
    DARK_COLORS = {
        'bg_primary': '#0d1117',
        'bg_secondary': '#161b22',
        'bg_tertiary': '#21262d',
        'accent': '#58a6ff',
        'text_primary': '#c9d1d9',
        'text_secondary': '#8b949e',
        'user_badge': '#238636',
        'assistant_badge': '#8957e5',
        'highlight': '#3d2a1e',
        'border': '#30363d',
        'shadow': '#000000',
        'btn_hover': '#2d333b',
    }

    # 浅色主题
    LIGHT_COLORS = {
        'bg_primary': '#ffffff',
        'bg_secondary': '#f6f8fa',
        'bg_tertiary': '#e8eaed',
        'accent': '#0969da',
        'text_primary': '#24292f',
        'text_secondary': '#57606a',
        'user_badge': '#1a7f37',
        'assistant_badge': '#8250df',
        'highlight': '#fff3cd',
        'border': '#d0d7de',
        'shadow': '#8b949e',
        'btn_hover': '#e8eaed',
    }

    # 滚动条颜色 - trough和父容器bg_secondary有明显对比
    DARK_SCROLLBAR = {
        'trough': '#16181d',  # 比bg_secondary(#1e2127)更暗
        'thumb': '#5a5a6a',
        'thumb_hover': '#7a7a8a',
        'thumb_active': '#9a9aaa',
    }

    LIGHT_SCROLLBAR = {
        'trough': '#f0f0f0',  # 比bg_secondary(#f6f8fa)更暗
        'thumb': '#b0b0b0',
        'thumb_hover': '#909090',
        'thumb_active': '#707070',
    }

    def __init__(self):
        super().__init__()
        self.title("MD 对话查看器")
        self.geometry("1600x800")
        self.minsize(1200, 600)
        self.is_dark_theme = True
        self.COLORS = self.DARK_COLORS.copy()
        self.SCROLLBAR_COLORS = self.DARK_SCROLLBAR.copy()
        
        # 窗口样式
        self.configure(bg=self.COLORS['bg_primary'])
        
        # 配置圆角窗口（Windows API）
        try:
            from ctypes import windll
            hwnd = windll.user32.GetParent(self.winfo_id())
            windll.dwmapi.DwmExtendFrameIntoClientArea(hwnd, None)
        except:
            pass

        logger.info("应用初始化")

        # 获取当前编译时间
        self.build_time = time.strftime("%Y-%m-%d %H:%M")
        
        self.parser = MarkdownParser()
        self.current_blocks = []
        self.current_raw_lines = []
        self.current_index = 0
        self.current_file = None
        self.load_queue = queue.Queue()
        self.search_results = []
        self.current_search_index = -1

        self.preview_v_scrollbar = None
        self.preview_h_scrollbar = None
        self.raw_v_scrollbar = None
        self.raw_h_scrollbar = None
        self.list_v_scrollbar = None
        self.list_h_scrollbar = None

        self._setup_ui()
        self._bind_shortcuts()
        
        # 获取 EXE 文件大小
        exe_path = sys.argv[0] if len(sys.argv) > 0 else ""
        if exe_path and os.path.exists(exe_path):
            exe_size = os.path.getsize(exe_path)
            if exe_size < 1024 * 1024:
                self.exe_size_str = f"{exe_size / 1024:.1f} KB"
            else:
                self.exe_size_str = f"{exe_size / (1024*1024):.2f} MB"
        else:
            self.exe_size_str = "未知"
        
        # 初始化编译时间和文件大小标签
        self.build_time_label.config(text=f"编译: {self.build_time}")
        self.file_size_label.config(text=f"EXE: {self.exe_size_str}")
        self.search_status_label.config(text="搜索: 已关闭 | Ctrl+F 开启")
        
        logger.info("UI 初始化完成")

    def _setup_ui(self):
        main_frame = tk.Frame(self, bg=self.COLORS['bg_primary'])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self._create_header(main_frame)
        self._create_search_bar(main_frame)

        content = tk.Frame(main_frame, bg=self.COLORS['bg_primary'])
        content.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=35)
        content.grid_columnconfigure(1, weight=25)
        content.grid_columnconfigure(2, weight=40)

        self._create_preview_panel(content)
        self._create_list_panel(content)
        self._create_raw_panel(content)

        self._create_status_bar(main_frame)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def _create_modern_frame(self, parent, **kwargs):
        """创建带圆角边框的现代框架"""
        frame = tk.Frame(parent, 
                         bg=self.COLORS['bg_secondary'],
                         bd=0,
                         highlightthickness=1,
                         highlightcolor=self.COLORS['border'],
                         **kwargs)
        return frame

    def _create_modern_button(self, parent, text, command, **kwargs):
        """创建美化按钮"""
        font_size = kwargs.pop('font_size', 10)
        btn = tk.Button(parent, text=text, command=command,
                       font=('Microsoft YaHei', font_size),
                       bg=self.COLORS.get('bg_tertiary', '#21262d'),
                       fg=self.COLORS['text_primary'],
                       activebackground=self.COLORS['btn_hover'],
                       activeforeground=self.COLORS['text_primary'],
                       relief=tk.FLAT,
                       cursor='hand2',
                       **kwargs)
        return btn

    def _bind_shortcuts(self):
        self.bind('<Up>', lambda e: self.prev_block())
        self.bind('<Down>', lambda e: self.next_block())
        self.bind('<Escape>', lambda e: self.hide_search())
        self.bind('<Control-KeyPress-f>', lambda e: self.show_search())
        self.bind('<Control-F>', lambda e: self.show_search())
        self.bind('<Return>', lambda e: self.next_search_result() if self.search_results else None)

    def _create_header(self, parent):
        header = tk.Frame(parent, bg=self.COLORS['bg_secondary'], height=50)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        # 顶部边框线
        tk.Frame(header, bg=self.COLORS['border'], height=1).pack(fill=tk.X)

        title = tk.Label(header, text="MD 对话查看器",
                        font=('Microsoft YaHei', 16, 'bold'),
                        fg=self.COLORS['text_primary'], bg=self.COLORS['bg_secondary'])
        title.pack(side=tk.LEFT, padx=20)

        nav_frame = tk.Frame(header, bg=self.COLORS['bg_secondary'])
        nav_frame.pack(side=tk.LEFT, expand=True)

        btn_style = {'font': ('Microsoft YaHei', 10), 'bg': self.COLORS['bg_tertiary'],
                    'fg': self.COLORS['text_primary'], 'relief': tk.FLAT, 
                    'cursor': 'hand2', 'bd': 0}
        
        prev_btn = self._create_modern_button(nav_frame, "◀ 上一条", self.prev_block, font_size=10)
        prev_btn.pack(side=tk.LEFT, padx=5)
        
        self.nav_count_label = tk.Label(nav_frame, text="0 / 0",
                 fg=self.COLORS['text_primary'], bg=self.COLORS['bg_secondary'],
                 font=('Microsoft YaHei', 11, 'bold'), padx=10)
        self.nav_count_label.pack(side=tk.LEFT, padx=5)
        
        next_btn = self._create_modern_button(nav_frame, "下一条 ▶", self.next_block, font_size=10)
        next_btn.pack(side=tk.LEFT, padx=5)

        info_frame = tk.Frame(header, bg=self.COLORS['bg_secondary'])
        info_frame.pack(side=tk.RIGHT, padx=20)

        # 主题切换按钮
        self.theme_btn = tk.Button(info_frame, text="☀️", command=self.toggle_theme,
                                   font=('Microsoft YaHei', 12), bg=self.COLORS['bg_secondary'],
                                   fg=self.COLORS['text_primary'], relief=tk.FLAT,
                                   cursor='hand2', bd=0, width=3)
        self.theme_btn.pack(side=tk.RIGHT, padx=5)

        # 导出按钮
        export_btn = self._create_modern_button(info_frame, "导出", self.export_filtered, font_size=10)
        export_btn.pack(side=tk.RIGHT, padx=5)

        # 编译时间（动态更新）
        self.file_size_label = tk.Label(info_frame, text="",
                fg=self.COLORS['text_secondary'],
                bg=self.COLORS['bg_secondary'],
                font=('Microsoft YaHei', 9))
        self.file_size_label.pack(side=tk.RIGHT, padx=10)
        
        self.build_time_label = tk.Label(info_frame, text="",
                fg=self.COLORS['text_secondary'],
                bg=self.COLORS['bg_secondary'],
                font=('Microsoft YaHei', 9))
        self.build_time_label.pack(side=tk.RIGHT, padx=10)
        
        tk.Label(info_frame, text="作者: ht182400",
                fg=self.COLORS['text_secondary'],
                bg=self.COLORS['bg_secondary'],
                font=('Microsoft YaHei', 9)).pack(side=tk.RIGHT, padx=10)
        
        tk.Label(info_frame, text="V1.0.0",
                fg=self.COLORS['text_secondary'],
                bg=self.COLORS['bg_secondary'],
                font=('Microsoft YaHei', 9)).pack(side=tk.RIGHT, padx=10)
        
        tk.Label(info_frame, text="2026-04-27",
                fg=self.COLORS['text_secondary'],
                bg=self.COLORS['bg_secondary'],
                font=('Microsoft YaHei', 9)).pack(side=tk.RIGHT, padx=10)

        open_btn = tk.Button(header, text="打开 MD 文件", command=self.open_file,
                 font=('Microsoft YaHei', 10), bg=self.COLORS['accent'],
                 fg='white', relief=tk.FLAT, padx=15, pady=5,
                 cursor='hand2', bd=0)
        open_btn.pack(side=tk.RIGHT, padx=20)

    def _create_search_bar(self, parent):
        self.search_frame = tk.Frame(parent, bg=self.COLORS['bg_secondary'], height=40)
        self.search_frame.pack(fill=tk.X, pady=(5, 0))
        self.search_frame.pack_propagate(False)
        self.search_frame.lower()

        tk.Label(self.search_frame, text="搜索:",
                fg=self.COLORS['text_primary'],
                bg=self.COLORS['bg_secondary'],
                font=('Microsoft YaHei', 10)).pack(side=tk.LEFT, padx=10)

        self.search_entry = tk.Entry(self.search_frame,
                                    bg=self.COLORS['bg_primary'],
                                    fg=self.COLORS['text_primary'],
                                    font=('Microsoft YaHei', 10),
                                    insertbackground=self.COLORS['accent'],
                                    relief=tk.FLAT, width=30,
                                    state=tk.DISABLED)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<Return>', lambda e: self.do_search())
        self.search_entry.bind('<Escape>', lambda e: self.hide_search())

        self.search_btn = tk.Button(self.search_frame, text="查找", command=self.do_search,
                 font=('Microsoft YaHei', 9), bg=self.COLORS['accent'],
                 fg='white', relief=tk.FLAT, padx=10, cursor='hand2', state=tk.DISABLED, bd=0)
        self.search_btn.pack(side=tk.LEFT, padx=5)

        self.prev_search_btn = self._create_modern_button(self.search_frame, "◀ 上一个", 
                                                          self.prev_search_result, font_size=9)
        self.prev_search_btn.pack(side=tk.LEFT, padx=2)
        self.prev_search_btn.config(state=tk.DISABLED)
        
        self.next_search_btn = self._create_modern_button(self.search_frame, "下一个 ▶", 
                                                          self.next_search_result, font_size=9)
        self.next_search_btn.pack(side=tk.LEFT, padx=2)
        self.next_search_btn.config(state=tk.DISABLED)

        self.close_search_btn = self._create_modern_button(self.search_frame, "✕", 
                                                           self.hide_search, font_size=10)
        self.close_search_btn.pack(side=tk.LEFT, padx=(5, 10))
        self.close_search_btn.bind('<Enter>', lambda e: self.status_label.config(text="关闭搜索 (ESC)"))
        self.close_search_btn.bind('<Leave>', lambda e: self._update_status())

        self.search_label = tk.Label(self.search_frame, text="(Ctrl+F 打开搜索)",
                fg=self.COLORS['text_secondary'],
                bg=self.COLORS['bg_secondary'],
                font=('Microsoft YaHei', 9))
        self.search_label.pack(side=tk.LEFT, padx=10)

    def _create_preview_panel(self, parent):
        frame = self._create_modern_frame(parent)
        frame.grid(row=0, column=0, sticky='nsew', padx=(0, 6))

        title_bar = tk.Frame(frame, bg=self.COLORS['bg_tertiary'])
        title_bar.pack(fill=tk.X)
        
        # 标题栏底部边框
        tk.Frame(title_bar, bg=self.COLORS['border'], height=1).pack(side=tk.BOTTOM, fill=tk.X)

        self.preview_title = tk.Label(title_bar, text="内容预览",
                fg=self.COLORS['text_primary'],
                bg=self.COLORS['bg_tertiary'],
                font=('Microsoft YaHei', 11, 'bold'),
                anchor='w')
        self.preview_title.pack(side=tk.LEFT, padx=10, pady=6)

        text_frame = tk.Frame(frame, bg=self.COLORS['bg_primary'])
        text_frame.pack(fill=tk.BOTH, expand=True)

        self.preview_text = tk.Text(text_frame, wrap=tk.NONE,
                                    bg=self.COLORS['bg_primary'],
                                    fg=self.COLORS['text_primary'],
                                    font=('Microsoft YaHei', 11),
                                    relief=tk.FLAT, padx=10, pady=10,
                                    insertbackground=self.COLORS['accent'],
                                    highlightthickness=0,
                                    bd=0)
        
        # 自定义滚动条
        self.preview_v_scrollbar = ModernScrollbar(text_frame, 'vertical',
                                                   command=self.preview_text.yview,
                                                   bg=self.SCROLLBAR_COLORS['trough'])
        self.preview_v_scrollbar.update_colors(self.SCROLLBAR_COLORS)
        self.preview_h_scrollbar = ModernScrollbar(text_frame, 'horizontal',
                                                   command=self.preview_text.xview,
                                                   bg=self.SCROLLBAR_COLORS['trough'])
        self.preview_h_scrollbar.update_colors(self.SCROLLBAR_COLORS)
        
        self.preview_text.config(xscrollcommand=self.preview_h_scrollbar.set,
                                  yscrollcommand=self.preview_v_scrollbar.set)
        self.preview_v_scrollbar.pack(side=tk.RIGHT, fill='y')
        self.preview_h_scrollbar.pack(side=tk.BOTTOM, fill='x')
        self.preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.preview_text.tag_configure('user', foreground='#4dae68', font=('Microsoft YaHei', 11, 'bold'))
        self.preview_text.tag_configure('assistant', foreground='#a371f7', font=('Microsoft YaHei', 11, 'bold'))
        self.preview_text.tag_configure('dim', foreground=self.COLORS['text_secondary'])
        self.preview_text.tag_configure('search_highlight', background='#ffff00', foreground='#000000')

        text_frame.bind('<MouseWheel>', lambda e: self.preview_text.yview_scroll(-1 * (e.delta // 120), 'units'))
        text_frame.bind('<Button-4>', lambda e: self.preview_text.yview_scroll(-3, 'units'))
        text_frame.bind('<Button-5>', lambda e: self.preview_text.yview_scroll(3, 'units'))

    def _create_list_panel(self, parent):
        frame = self._create_modern_frame(parent)
        frame.grid(row=0, column=1, sticky='nsew', padx=6)

        title_bar = tk.Frame(frame, bg=self.COLORS['bg_tertiary'])
        title_bar.pack(fill=tk.X)
        
        tk.Frame(title_bar, bg=self.COLORS['border'], height=1).pack(side=tk.BOTTOM, fill=tk.X)
        
        self.list_title = tk.Label(title_bar, text="对话列表 (0 条)",
                                   fg=self.COLORS['text_primary'],
                                   bg=self.COLORS['bg_tertiary'],
                                   font=('Microsoft YaHei', 11, 'bold'),
                                   anchor='w')
        self.list_title.pack(side=tk.LEFT, padx=10, pady=6)

        canvas_frame = tk.Frame(frame, bg=self.COLORS['bg_secondary'])
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.list_canvas = tk.Canvas(canvas_frame, bg=self.COLORS['bg_secondary'],
                                     highlightthickness=0, relief=tk.FLAT,
                                     xscrollincrement=1, scrollregion=(0, 0, 1000, 1000))
        
        self.list_v_scrollbar = ModernScrollbar(canvas_frame, 'vertical',
                                               command=self.list_canvas.yview,
                                               bg=self.SCROLLBAR_COLORS['trough'])
        self.list_v_scrollbar.update_colors(self.SCROLLBAR_COLORS)
        self.list_h_scrollbar = ModernScrollbar(canvas_frame, 'horizontal',
                                               command=self.list_canvas.xview,
                                               bg=self.SCROLLBAR_COLORS['trough'])
        self.list_h_scrollbar.update_colors(self.SCROLLBAR_COLORS)
        
        self.list_canvas.config(yscrollcommand=self.list_v_scrollbar.set,
                                xscrollcommand=self.list_h_scrollbar.set)
        self.list_v_scrollbar.pack(side=tk.RIGHT, fill='y')
        self.list_h_scrollbar.pack(side=tk.BOTTOM, fill='x')
        self.list_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.list_inner = tk.Frame(self.list_canvas, bg=self.COLORS['bg_secondary'])
        self.list_window = self.list_canvas.create_window((0, 0), window=self.list_inner,
                                                           anchor='nw', tags='inner')

        self.list_inner.bind('<Configure>', self._on_inner_configure)
        self.list_canvas.bind('<Configure>', self._on_canvas_configure)

        def on_mousewheel(e):
            self.list_canvas.yview_scroll(-1 * (e.delta // 120), 'units')
        def on_mousewheel_linux(e):
            self.list_canvas.yview_scroll(-3 if e.num == 4 else 3, 'units')
        
        canvas_frame.bind('<MouseWheel>', on_mousewheel)
        canvas_frame.bind('<Button-4>', on_mousewheel_linux)
        canvas_frame.bind('<Button-5>', on_mousewheel_linux)
        self.list_inner.bind('<MouseWheel>', on_mousewheel)
        self.list_inner.bind('<Button-4>', on_mousewheel_linux)
        self.list_inner.bind('<Button-5>', on_mousewheel_linux)
        self.list_canvas.bind('<MouseWheel>', on_mousewheel)
        self.list_canvas.bind('<Button-4>', on_mousewheel_linux)
        self.list_canvas.bind('<Button-5>', on_mousewheel_linux)

        self.block_widgets = []

    def _on_inner_configure(self, event=None):
        bbox = self.list_canvas.bbox('all')
        if bbox:
            canvas_width = self.list_canvas.winfo_width()
            scroll_width = max(bbox[2], canvas_width + 100)
            self.list_canvas.configure(scrollregion=(0, 0, scroll_width, bbox[3]))

    def _on_canvas_configure(self, event=None):
        pass

    def _create_raw_panel(self, parent):
        frame = self._create_modern_frame(parent)
        frame.grid(row=0, column=2, sticky='nsew', padx=(6, 0))

        title_bar = tk.Frame(frame, bg=self.COLORS['bg_tertiary'])
        title_bar.pack(fill=tk.X)
        
        tk.Frame(title_bar, bg=self.COLORS['border'], height=1).pack(side=tk.BOTTOM, fill=tk.X)
        
        self.raw_title = tk.Label(title_bar, text="原始文件",
                                  fg=self.COLORS['text_primary'],
                                  bg=self.COLORS['bg_tertiary'],
                                  font=('Microsoft YaHei', 11, 'bold'),
                                  anchor='w')
        self.raw_title.pack(side=tk.LEFT, padx=10, pady=6)

        text_frame = tk.Frame(frame, bg=self.COLORS['bg_secondary'])
        text_frame.pack(fill=tk.BOTH, expand=True)

        self.raw_text = tk.Text(text_frame, wrap=tk.NONE,
                                bg=self.COLORS['bg_primary'],
                                fg=self.COLORS['text_primary'],
                                font=('Consolas', 10),
                                relief=tk.FLAT, padx=0, pady=10,
                                insertbackground=self.COLORS['accent'],
                                state=tk.DISABLED,
                                highlightthickness=0,
                                bd=0)
        
        self.raw_v_scrollbar = ModernScrollbar(text_frame, 'vertical',
                                               command=self.raw_text.yview,
                                               bg=self.SCROLLBAR_COLORS['trough'])
        self.raw_v_scrollbar.update_colors(self.SCROLLBAR_COLORS)
        self.raw_h_scrollbar = ModernScrollbar(text_frame, 'horizontal',
                                               command=self.raw_text.xview,
                                               bg=self.SCROLLBAR_COLORS['trough'])
        self.raw_h_scrollbar.update_colors(self.SCROLLBAR_COLORS)
        
        self.raw_text.config(xscrollcommand=self.raw_h_scrollbar.set,
                            yscrollcommand=self.raw_v_scrollbar.set)
        
        self.raw_v_scrollbar.pack(side=tk.RIGHT, fill='y')
        self.raw_h_scrollbar.pack(side=tk.BOTTOM, fill='x')
        self.raw_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.raw_text.tag_configure('highlight', background=self.COLORS['highlight'])
        self.raw_text.tag_configure('search_highlight', background='#ffff00', foreground='#000000')

        text_frame.bind('<MouseWheel>', lambda e: self.raw_text.yview_scroll(-1 * (e.delta // 120), 'units'))
        text_frame.bind('<Button-4>', lambda e: self.raw_text.yview_scroll(-3, 'units'))
        text_frame.bind('<Button-5>', lambda e: self.raw_text.yview_scroll(3, 'units'))

    def _create_status_bar(self, parent):
        status = tk.Frame(parent, bg=self.COLORS['bg_tertiary'], height=28)
        status.pack(fill=tk.X, pady=(8, 0))
        status.pack_propagate(False)
        
        # 顶部边框
        tk.Frame(status, bg=self.COLORS['border'], height=1).pack(fill=tk.X)

        self.status_label = tk.Label(status, text="就绪 | 过滤: Tool Call、<think> 思考过程 | Ctrl+F 搜索",
                                      fg=self.COLORS['text_secondary'],
                                      bg=self.COLORS['bg_tertiary'],
                                      font=('Microsoft YaHei', 9),
                                      anchor='w')
        self.status_label.pack(side=tk.LEFT, padx=10)
        
        self.search_status_label = tk.Label(status, text="搜索: 已关闭",
                                      fg=self.COLORS['text_secondary'],
                                      bg=self.COLORS['bg_tertiary'],
                                      font=('Microsoft YaHei', 9))
        self.search_status_label.pack(side=tk.RIGHT, padx=10)

    def toggle_theme(self):
        self.is_dark_theme = not self.is_dark_theme
        if self.is_dark_theme:
            self.COLORS = self.DARK_COLORS.copy()
            self.SCROLLBAR_COLORS = self.DARK_SCROLLBAR.copy()
            self.theme_btn.config(text="☀️")
        else:
            self.COLORS = self.LIGHT_COLORS.copy()
            self.SCROLLBAR_COLORS = self.LIGHT_SCROLLBAR.copy()
            self.theme_btn.config(text="🌙")

        self.configure(bg=self.COLORS['bg_primary'])
        self._update_scrollbar_colors()
        self._refresh_ui_colors()

        if self.current_blocks:
            self._go_to_block(self.current_index)

    def _update_scrollbar_colors(self):
        """更新所有滚动条颜色"""
        scrollbars = [
            self.preview_v_scrollbar, self.preview_h_scrollbar,
            self.list_v_scrollbar, self.list_h_scrollbar,
            self.raw_v_scrollbar, self.raw_h_scrollbar
        ]
        for sb in scrollbars:
            if sb and hasattr(sb, 'update_colors'):
                sb.update_colors(self.SCROLLBAR_COLORS)

    def _refresh_ui_colors(self):
        self.configure(bg=self.COLORS['bg_primary'])
        self._update_all_widgets(self)

    def _update_all_widgets(self, parent):
        """递归更新所有子组件的颜色"""
        try:
            widget_class = parent.winfo_class()
        except:
            return

        try:
            if widget_class in ['Frame', 'Labelframe']:
                bg = parent.cget('bg')
                if bg.lower() in ['#161b22', '#0d1117', '#21262d', '#f6f8fa', '#e8eaed']:
                    parent.configure(bg=self.COLORS['bg_secondary'])
                parent.configure(highlightbackground=self.COLORS['border'])
            elif widget_class == 'Canvas':
                parent.configure(bg=self.COLORS['bg_secondary'])
            elif widget_class == 'Text':
                parent.configure(bg=self.COLORS['bg_primary'], fg=self.COLORS['text_primary'])
                try:
                    parent.tag_config('line_num', foreground=self.COLORS['text_secondary'], background=self.COLORS['bg_secondary'])
                    parent.tag_config('code', background=self.COLORS['bg_tertiary'], foreground=self.COLORS['text_primary'])
                    parent.tag_config('highlight', background=self.COLORS['highlight'], foreground=self.COLORS['text_primary'])
                except:
                    pass
            elif widget_class == 'Label':
                bg = parent.cget('bg')
                if bg.lower() in ['#21262d', '#e8eaed']:
                    parent.configure(bg=self.COLORS['bg_tertiary'])
                elif bg.lower() in ['#161b22', '#0d1117', '#f6f8fa', '#ffffff']:
                    parent.configure(bg=self.COLORS['bg_secondary'])
            elif widget_class == 'Button':
                bg = parent.cget('bg')
                if bg == '#58a6ff' or bg == '#0969da':
                    parent.configure(bg=self.COLORS['accent'])
                elif bg == '#238636' or bg == '#1a7f37':
                    parent.configure(bg=self.COLORS['user_badge'])
                elif bg == '#8957e5' or bg == '#8250df':
                    parent.configure(bg=self.COLORS['assistant_badge'])
        except:
            pass

        try:
            for child in parent.winfo_children():
                self._update_all_widgets(child)
        except:
            pass

    def open_file(self):
        filepath = filedialog.askopenfilename(
            title="选择 MD 文件",
            filetypes=[("Markdown 文件", "*.md"), ("所有文件", "*.*")]
        )
        if not filepath:
            return

        logger.info(f"用户选择文件: {filepath}")
        self.current_file = filepath
        self._load_file_async(filepath)

    def _load_file_async(self, filepath):
        self.status_label.config(text="正在加载文件...")
        self.preview_text.delete(1.0, tk.END)
        self.preview_text.insert(tk.END, "\n\n\n正在加载文件...\n\n请稍候...", 'dim')
        self.preview_title.config(text="内容预览 (加载中...)")

        def load_thread():
            try:
                blocks, raw_lines = self.parser.parse_file(filepath)
                self.load_queue.put(('success', blocks, raw_lines))
            except Exception as e:
                logger.error(f"加载失败: {e}")
                self.load_queue.put(('error', str(e), None))

        threading.Thread(target=load_thread, daemon=True).start()
        self.after(100, self._check_load_result)

    def _check_load_result(self):
        try:
            result = self.load_queue.get_nowait()
            if result[0] == 'success':
                _, blocks, raw_lines = result
                self._on_file_loaded(blocks, raw_lines)
            else:
                _, error, _ = result
                self.preview_text.delete(1.0, tk.END)
                self.preview_text.insert(tk.END, f"加载失败: {error}", 'dim')
                self.status_label.config(text="加载失败")
                self.preview_title.config(text="内容预览")
        except queue.Empty:
            self.after(100, self._check_load_result)

    def _on_file_loaded(self, blocks, raw_lines):
        logger.info(f"文件加载成功: {len(blocks)} 个块")
        self.current_blocks = blocks
        self.current_raw_lines = raw_lines
        self.current_index = 0
        self.search_results = []
        self.current_search_index = -1

        self.nav_count_label.config(text=f"1 / {len(blocks)}")

        self._rebuild_list()
        self._update_raw_display()
        self._go_to_block(0)
        self._update_status()

    def _update_status(self):
        if self.current_file:
            filename = os.path.basename(self.current_file)
            total = len(self.current_blocks)
            filter_info = "过滤: Tool Call、<think> 思考过程"
            if total > 0:
                self.status_label.config(text=f"{filename} | 行数: {len(self.current_raw_lines)} | 块数: {total} | {filter_info}")
            else:
                self.status_label.config(text=f"{filename} | 行数: {len(self.current_raw_lines)} | {filter_info}")
        else:
            self.status_label.config(text="就绪 | 过滤: Tool Call、<think> 思考过程 | Ctrl+F 搜索")

    def _rebuild_list(self):
        for widget in self.block_widgets:
            widget.destroy()
        self.block_widgets = []

        for i, block in enumerate(self.current_blocks):
            block_type = block['type']
            content = block['content'][:60].replace('\n', ' ')
            if len(block['content']) > 60:
                content += '...'

            bg = self.COLORS['bg_secondary']
            if block_type == 'user':
                badge_color = self.COLORS['user_badge']
                badge_text = "用户"
            else:
                badge_color = self.COLORS['assistant_badge']
                badge_text = "助手"

            orig_bg = bg

            item = tk.Frame(self.list_inner, bg=bg, cursor='hand2', takefocus=0)
            item.pack(fill=tk.X, padx=4, pady=2)

            badge = tk.Label(item, text=badge_text, bg=badge_color,
                           fg='white', font=('Microsoft YaHei', 8, 'bold'),
                           width=4, anchor='center', takefocus=0)
            badge.pack(side=tk.LEFT, padx=(0, 8), pady=6)

            info = tk.Frame(item, bg=bg, takefocus=0)
            info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            label1 = tk.Label(info, text=content,
                    fg=self.COLORS['text_primary'], bg=bg,
                    font=('Microsoft YaHei', 9), anchor='w', takefocus=0)
            label1.pack(fill=tk.X)

            label2 = tk.Label(info, text=f"#{i+1} L{block['start_line']}-{block['end_line']}",
                    fg=self.COLORS['text_secondary'], bg=bg,
                    font=('Microsoft YaHei', 8), anchor='w', takefocus=0)
            label2.pack(fill=tk.X)

            click_idx = i

            def make_click_handler(idx):
                return lambda e: self._go_to_block(idx)

            for w in [item, badge, info, label1, label2]:
                w.bind('<Button-1>', make_click_handler(click_idx))
                w.bind('<Enter>', lambda e, w=w, ob=orig_bg: w.config(bg=self.COLORS['bg_tertiary']))
                w.bind('<Leave>', lambda e, w=w, ob=orig_bg: w.config(bg=ob))
                w.bind('<MouseWheel>', lambda e: self.list_canvas.yview_scroll(-1 * (e.delta // 120), 'units'))
                w.bind('<Button-4>', lambda e: self.list_canvas.yview_scroll(-3, 'units'))
                w.bind('<Button-5>', lambda e: self.list_canvas.yview_scroll(3, 'units'))

            self.block_widgets.append(item)

        self.list_title.config(text=f"对话列表 ({len(self.current_blocks)} 条)")
        self._on_inner_configure()

    def _update_raw_display(self):
        self.raw_text.config(state=tk.NORMAL)
        self.raw_text.delete(1.0, tk.END)

        for i, line in enumerate(self.current_raw_lines, 1):
            self.raw_text.insert(tk.END, f"{i:5d}  {line}")

        self.raw_text.config(state=tk.DISABLED)

    def _go_to_block(self, index):
        if not self.current_blocks or index < 0 or index >= len(self.current_blocks):
            return

        self.current_index = index
        block = self.current_blocks[index]

        self.nav_count_label.config(text=f"{index+1} / {len(self.current_blocks)}")

        for i, widget in enumerate(self.block_widgets):
            if i == index:
                widget.config(bg=self.COLORS['accent'])
            else:
                widget.config(bg=self.COLORS['bg_secondary'])

        self.list_canvas.update_idletasks()
        if self.block_widgets:
            widget = self.block_widgets[index]
            y = widget.winfo_y()
            height = self.list_canvas.winfo_height()
            total_height = self.list_inner.winfo_reqheight()
            if total_height > 0:
                ratio = max(0, min(1, (y - height/2) / total_height))
                self.list_canvas.yview_moveto(ratio)

        self.preview_text.delete(1.0, tk.END)
        content = block['content']

        if block['type'] == 'user':
            self.preview_text.insert(tk.END, f"[用户 #{index+1}]\n\n", 'user')
        else:
            self.preview_text.insert(tk.END, f"[CodeBuddy #{index+1}]\n\n", 'assistant')

        self.preview_text.insert(tk.END, content)

        total = len(self.current_blocks)
        block_type = "用户" if block['type'] == 'user' else "助手"
        self.preview_title.config(text=f"内容预览 - {block_type} #{index+1} / 共 {total} 条")

        self.preview_text.yview_moveto(0)

        start = block['start_line']
        end = block['end_line']

        self.raw_text.tag_remove('highlight', 1.0, tk.END)
        if start <= end:
            self.raw_text.tag_add('highlight', f"{start}.0", f"{end}.0")

        self.raw_text.see(f"{start}.0")

        self.raw_title.config(text=f"原始文件 (行 {start}-{end})")

        self._highlight_search_in_all()

    def prev_block(self):
        if self.current_index > 0:
            self._go_to_block(self.current_index - 1)

    def next_block(self):
        if self.current_index < len(self.current_blocks) - 1:
            self._go_to_block(self.current_index + 1)

    def focus_search(self):
        self.search_frame.lift()
        self.search_entry.focus_set()

    def show_search(self):
        self.search_frame.lift()
        self.search_entry.config(state=tk.NORMAL)
        self.search_btn.config(state=tk.NORMAL)
        self.prev_search_btn.config(state=tk.NORMAL)
        self.next_search_btn.config(state=tk.NORMAL)
        self.close_search_btn.config(state=tk.NORMAL)
        self.search_entry.focus_set()
        self.search_label.config(text="请输入搜索内容")
        self.search_status_label.config(text="搜索: 已开启 | ESC 关闭")
        self.status_label.config(text="输入关键词后按回车搜索")

    def hide_search(self):
        self.search_frame.lower()
        self.search_entry.delete(0, tk.END)
        self.search_label.config(text="(Ctrl+F 打开搜索)")
        self.search_results = []
        self.current_search_index = -1
        
        self.search_entry.config(state=tk.DISABLED)
        self.search_btn.config(state=tk.DISABLED)
        self.prev_search_btn.config(state=tk.DISABLED)
        self.next_search_btn.config(state=tk.DISABLED)
        self.close_search_btn.config(state=tk.DISABLED)
        
        self.preview_text.tag_remove('search_highlight', '1.0', tk.END)
        self.raw_text.tag_remove('search_highlight', '1.0', tk.END)
        self._update_list_search_highlight()
        
        self.search_status_label.config(text="搜索: 已关闭 | Ctrl+F 开启")
        self._update_status()

    def _highlight_search_in_all(self):
        keyword = self.search_entry.get().strip()
        if not keyword:
            return
        
        self.preview_text.tag_remove('search_highlight', '1.0', tk.END)
        self.raw_text.tag_remove('search_highlight', '1.0', tk.END)
        
        highlight_color = '#ffff00'
        highlight_fg = '#000000'
        self.preview_text.tag_config('search_highlight', background=highlight_color, foreground=highlight_fg)
        self.raw_text.tag_config('search_highlight', background=highlight_color, foreground=highlight_fg)
        
        content = self.preview_text.get('1.0', tk.END)
        start_pos = '1.0'
        while True:
            pos = self.preview_text.search(keyword, start_pos, tk.END, nocase=True)
            if not pos:
                break
            end_pos = f"{pos}+{len(keyword)}c"
            self.preview_text.tag_add('search_highlight', pos, end_pos)
            start_pos = end_pos
        
        start_line = self.current_blocks[self.current_index]['start_line']
        end_line = self.current_blocks[self.current_index]['end_line']
        start_pos = f"{start_line}.0"
        end_pos = f"{end_line}.end"
        pos = f"{start_line}.0"
        while True:
            pos = self.raw_text.search(keyword, pos, end_pos, nocase=True)
            if not pos:
                break
            end_pos_search = f"{pos}+{len(keyword)}c"
            self.raw_text.tag_add('search_highlight', pos, end_pos_search)
            pos = end_pos_search
        
        self._update_list_search_highlight()

    def _update_list_search_highlight(self):
        keyword = self.search_entry.get().strip()
        if not keyword:
            return
        
        for i, widget in enumerate(self.block_widgets):
            for child in widget.winfo_children():
                try:
                    if child.winfo_class() == 'Label':
                        text = child.cget('text')
                        if keyword.lower() in text.lower():
                            if i == self.current_index:
                                child.config(bg=self.COLORS['accent'])
                            else:
                                child.config(bg='#ffff00')
                        else:
                            if i == self.current_index:
                                child.config(bg=self.COLORS['accent'])
                            else:
                                child.config(bg=self.COLORS['bg_secondary'])
                except:
                    pass

    def do_search(self):
        keyword = self.search_entry.get().strip()
        if not keyword:
            return

        self.search_results = []
        for i, block in enumerate(self.current_blocks):
            raw_lines = '\n'.join(self.current_raw_lines[block['start_line']-1:block['end_line']])
            if keyword.lower() in block['content'].lower() or keyword.lower() in raw_lines.lower():
                self.search_results.append(i)

        if self.search_results:
            self.current_search_index = 0
            self._go_to_block(self.search_results[0])
            self.search_label.config(text=f"找到 {len(self.search_results)} 条, 第 1 条")
        else:
            self.search_label.config(text="未找到")
            self.current_search_index = -1

    def prev_search_result(self):
        if not self.search_results:
            return
        if self.current_search_index <= 0:
            self.current_search_index = len(self.search_results) - 1
        else:
            self.current_search_index -= 1
        idx = self.search_results[self.current_search_index]
        self._go_to_block(idx)
        self.search_label.config(text=f"找到 {len(self.search_results)} 条, 第 {self.current_search_index+1} 条")

    def next_search_result(self):
        if not self.search_results:
            return
        self.current_search_index = (self.current_search_index + 1) % len(self.search_results)
        idx = self.search_results[self.current_search_index]
        self._go_to_block(idx)
        self.search_label.config(text=f"找到 {len(self.search_results)} 条, 第 {self.current_search_index+1} 条")

    def export_filtered(self):
        if not self.current_blocks:
            messagebox.showwarning("警告", "没有可导出的内容")
            return

        filepath = filedialog.asksaveasfilename(
            title="导出过滤后的对话",
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("JSON 文件", "*.json"), ("Markdown 文件", "*.md")],
            initialfile="filtered_conversation"
        )

        if not filepath:
            return

        try:
            if filepath.endswith('.json'):
                data = []
                for i, block in enumerate(self.current_blocks):
                    data.append({
                        'index': i + 1,
                        'type': block['type'],
                        'content': block['content'],
                        'start_line': block['start_line'],
                        'end_line': block['end_line']
                    })
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            else:
                with open(filepath, 'w', encoding='utf-8') as f:
                    for i, block in enumerate(self.current_blocks):
                        prefix = "【用户】" if block['type'] == 'user' else "【CodeBuddy】"
                        f.write(f"{'='*60}\n")
                        f.write(f"{prefix} #{i+1} (行 {block['start_line']}-{block['end_line']})\n")
                        f.write(f"{'='*60}\n\n")
                        f.write(block['content'])
                        f.write("\n\n")

            messagebox.showinfo("成功", f"已导出到:\n{filepath}")
            logger.info(f"导出成功: {filepath}")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败:\n{str(e)}")
            logger.error(f"导出失败: {e}")

    def on_closing(self):
        logger.info("应用关闭")
        self.destroy()


if __name__ == '__main__':
    logger.info("应用启动")
    app = ModernChatViewer()
    app.mainloop()
