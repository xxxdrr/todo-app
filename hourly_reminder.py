#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
整点提醒脚本
由 Windows 任务计划程序在每个整点触发
使用 tkinter 显示自定义弹窗，支持打开主界面
"""

import json
import datetime
import tkinter as tk
from tkinter import ttk
import subprocess
import sys
from pathlib import Path


def open_main_app():
    """打开主程序"""
    app_path = Path(__file__).parent / "todo_app.py"
    if app_path.exists():
        subprocess.Popen([sys.executable, str(app_path)])
    else:
        # 尝试使用 run.bat
        run_bat = Path(__file__).parent / "run.bat"
        if run_bat.exists():
            subprocess.Popen([str(run_bat)], shell=True)


def show_reminder():
    """显示整点提醒"""
    data_file = Path.home() / "todo_app_data" / "tasks.json"

    tasks = {}
    if data_file.exists():
        try:
            with open(data_file, 'r', encoding='utf-8') as f:
                tasks = json.load(f)
        except:
            pass

    today = datetime.date.today().strftime("%Y-%m-%d")
    today_tasks = tasks.get(today, [])
    pending_tasks = [t for t in today_tasks if not t.get("completed", False)]

    now = datetime.datetime.now()
    time_str = now.strftime("%H:%M")

    # 创建弹窗
    root = tk.Tk()
    root.title(f"⏰ {time_str} 整点提醒")
    root.attributes('-topmost', True)
    root.resizable(False, False)

    # 设置窗口大小和位置
    root.geometry("350x250")
    root.update_idletasks()
    x = (root.winfo_screenwidth() - 350) // 2
    y = (root.winfo_screenheight() - 250) // 2
    root.geometry(f"350x250+{x}+{y}")

    # 设置背景色
    root.configure(bg='#f0f0f0')

    # 主框架
    main_frame = tk.Frame(root, bg='#f0f0f0', padx=15, pady=10)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # 标题
    title_label = tk.Label(
        main_frame,
        text=f"⏰ {time_str} 整点提醒",
        font=('微软雅黑', 14, 'bold'),
        bg='#f0f0f0',
        fg='#333333'
    )
    title_label.pack(pady=(0, 10))

    # 任务内容
    if pending_tasks:
        content_text = f"你有 {len(pending_tasks)} 个待办任务:\n\n"
        for i, task in enumerate(pending_tasks[:5], 1):
            content_text += f"{i}. {task['text']}\n"
        if len(pending_tasks) > 5:
            content_text += f"... 还有 {len(pending_tasks) - 5} 个任务"
    else:
        content_text = "今天没有待办任务，太棒了！"

    content_label = tk.Label(
        main_frame,
        text=content_text,
        font=('微软雅黑', 10),
        bg='#f0f0f0',
        fg='#333333',
        justify=tk.LEFT,
        anchor=tk.W
    )
    content_label.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

    # 按钮框架
    button_frame = tk.Frame(main_frame, bg='#f0f0f0')
    button_frame.pack(fill=tk.X)

    # 打开主界面按钮
    open_btn = tk.Button(
        button_frame,
        text="📋 打开主界面",
        font=('微软雅黑', 10, 'bold'),
        bg='#4CAF50',
        fg='white',
        relief=tk.FLAT,
        padx=20,
        pady=8,
        command=lambda: [open_main_app(), root.destroy()]
    )
    open_btn.pack(side=tk.LEFT, padx=(0, 10))

    # 关闭按钮
    close_btn = tk.Button(
        button_frame,
        text="关闭",
        font=('微软雅黑', 10),
        bg='#999999',
        fg='white',
        relief=tk.FLAT,
        padx=20,
        pady=8,
        command=root.destroy
    )
    close_btn.pack(side=tk.LEFT)

    # 绑定回车键
    root.bind('<Return>', lambda e: [open_main_app(), root.destroy()])
    # 绑定 ESC 键
    root.bind('<Escape>', lambda e: root.destroy())

    # 设置焦点到打开按钮
    open_btn.focus_set()

    root.mainloop()


if __name__ == "__main__":
    show_reminder()
