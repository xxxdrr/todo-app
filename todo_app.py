#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日待办清单应用
功能：
1. 开机自动启动
2. Edge浏览器打开时提醒
3. 支持导入多天的任务清单
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
import sys
import datetime
import threading
import time
import subprocess
import winreg
import psutil
from pathlib import Path


class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("每日待办清单")
        self.root.geometry("700x750")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # 数据存储路径
        self.data_dir = Path.home() / "todo_app_data"
        self.data_dir.mkdir(exist_ok=True)
        self.data_file = self.data_dir / "tasks.json"
        self.notes_file = self.data_dir / "notes.json"

        # 任务数据结构: {date: [task1, task2, ...]}
        self.tasks = self.load_tasks()

        # 随心记数据
        self.notes = self.load_notes()

        # 启动时顺延未完成任务
        self.carried_count = self.carry_over_pending_tasks()

        # Edge检测状态
        self.edge_detected = False
        self.last_edge_state = False

        # 创建UI
        self.create_ui()

        # 设置开机启动
        self.setup_autostart()

        # 设置整点提醒任务计划
        self.setup_hourly_reminder_task()

        # 启动Edge检测线程
        self.start_edge_monitor()

    def create_ui(self):
        """创建用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # ===== 上半部分：任务管理 =====

        # 标题
        title_label = ttk.Label(main_frame, text="📅 每日待办清单", font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 10))

        # 日期选择
        ttk.Label(main_frame, text="日期:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.date_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        self.date_entry = ttk.Entry(main_frame, textvariable=self.date_var, width=15)
        self.date_entry.grid(row=1, column=1, sticky=tk.W, pady=5)

        # 今天按钮
        ttk.Button(main_frame, text="今天", command=self.set_today).grid(row=1, column=2, padx=5)

        # 任务输入框
        ttk.Label(main_frame, text="新任务:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.task_var = tk.StringVar()
        self.task_entry = ttk.Entry(main_frame, textvariable=self.task_var, width=40)
        self.task_entry.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=5)
        self.task_entry.bind("<Return>", lambda e: self.add_task())

        # 添加任务按钮
        ttk.Button(main_frame, text="添加任务", command=self.add_task).grid(row=2, column=3, padx=5)

        # 任务列表
        ttk.Label(main_frame, text="任务列表:").grid(row=3, column=0, sticky=tk.W, pady=(10, 5))
        self.task_listbox = tk.Listbox(main_frame, height=10, width=50)
        self.task_listbox.grid(row=4, column=0, columnspan=4, pady=5, sticky=(tk.W, tk.E))
        self.task_listbox.bind("<Double-1>", self.toggle_task)

        # 滚动条
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.task_listbox.yview)
        scrollbar.grid(row=4, column=4, sticky=(tk.N, tk.S))
        self.task_listbox.config(yscrollcommand=scrollbar.set)

        # 操作按钮框架
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=5, column=0, columnspan=4, pady=5)

        ttk.Button(btn_frame, text="删除选中", command=self.delete_task).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="标记完成", command=self.mark_completed).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="清空完成", command=self.clear_completed).pack(side=tk.LEFT, padx=5)

        # 分隔线
        ttk.Separator(btn_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)

        # 顺延任务按钮
        ttk.Button(btn_frame, text="顺延未完成", command=self.carry_over_now).pack(side=tk.LEFT, padx=5)

        # 导入导出按钮
        ttk.Button(btn_frame, text="导入任务", command=self.import_tasks).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="导出任务", command=self.export_tasks).pack(side=tk.LEFT, padx=5)

        # 分隔线
        ttk.Separator(btn_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)

        # 整点提醒开关
        self.reminder_enabled = tk.BooleanVar(value=self.load_reminder_setting())
        self.reminder_btn = ttk.Button(
            btn_frame,
            text=self.get_reminder_btn_text(),
            command=self.toggle_reminder
        )
        self.reminder_btn.pack(side=tk.LEFT, padx=5)

        # ===== 分隔线 =====
        ttk.Separator(main_frame, orient=tk.HORIZONTAL).grid(row=6, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)

        # ===== 下半部分：随心记 =====

        # 随心记标题
        notes_title = ttk.Label(main_frame, text="📝 随心记", font=("Arial", 12, "bold"))
        notes_title.grid(row=7, column=0, sticky=tk.W, pady=(0, 5))

        # 随心记输入框
        self.note_var = tk.StringVar()
        note_entry = ttk.Entry(main_frame, textvariable=self.note_var, width=50)
        note_entry.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        note_entry.bind("<Return>", lambda e: self.add_note())

        ttk.Button(main_frame, text="添加", command=self.add_note).grid(row=8, column=3, padx=5)

        # 笔记列表（显示最近5条）
        self.notes_listbox = tk.Listbox(main_frame, height=5, width=50)
        self.notes_listbox.grid(row=9, column=0, columnspan=4, pady=5, sticky=(tk.W, tk.E))

        # 笔记滚动条
        notes_scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.notes_listbox.yview)
        notes_scrollbar.grid(row=9, column=4, sticky=(tk.N, tk.S))
        self.notes_listbox.config(yscrollcommand=notes_scrollbar.set)

        # 笔记操作按钮
        notes_btn_frame = ttk.Frame(main_frame)
        notes_btn_frame.grid(row=10, column=0, columnspan=4, pady=(5, 0))

        ttk.Button(notes_btn_frame, text="查看全部", command=self.show_all_notes).pack(side=tk.LEFT, padx=5)
        ttk.Button(notes_btn_frame, text="删除选中", command=self.delete_note).pack(side=tk.LEFT, padx=5)
        ttk.Button(notes_btn_frame, text="清空全部", command=self.clear_notes).pack(side=tk.LEFT, padx=5)

        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.grid(row=11, column=0, columnspan=5, sticky=(tk.W, tk.E), pady=(10, 0))

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # 更新任务列表
        self.update_task_list()

        # 更新笔记列表
        self.update_notes_list()

        # 显示顺延信息
        if self.carried_count > 0:
            self.status_var.set(f"已顺延 {self.carried_count} 个未完成任务到今天")

    def set_today(self):
        """设置为今天"""
        self.date_var.set(datetime.date.today().strftime("%Y-%m-%d"))
        self.update_task_list()

    def load_tasks(self):
        """从文件加载任务"""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_tasks(self):
        """保存任务到文件"""
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.tasks, f, ensure_ascii=False, indent=2)

    def carry_over_pending_tasks(self):
        """顺延未完成任务到今天"""
        today = datetime.date.today().strftime("%Y-%m-%d")
        today_obj = datetime.date.today()
        carried_count = 0

        # 遍历所有日期，找到昨天及之前的未完成任务
        for date_str, tasks in list(self.tasks.items()):
            try:
                date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                continue

            # 跳过今天及未来的日期
            if date_obj >= today_obj:
                continue

            # 获取未完成任务
            pending_tasks = [t for t in tasks if not t.get("completed", False)]

            if pending_tasks:
                # 确保今天有任务列表
                if today not in self.tasks:
                    self.tasks[today] = []

                # 获取今天已有任务的文本，避免重复
                existing_texts = [t["text"] for t in self.tasks[today]]

                for task in pending_tasks:
                    if task["text"] not in existing_texts:
                        # 添加顺延任务，保留原始创建时间
                        self.tasks[today].append({
                            "text": task["text"],
                            "completed": False,
                            "created": task.get("created", datetime.datetime.now().isoformat()),
                            "carried_over": True,
                            "original_date": date_str
                        })
                        carried_count += 1

        # 保存更新后的任务
        if carried_count > 0:
            self.save_tasks()
            return carried_count
        return 0

    def carry_over_now(self):
        """手动顺延未完成任务"""
        carried_count = self.carry_over_pending_tasks()
        if carried_count > 0:
            self.update_task_list()
            self.status_var.set(f"已顺延 {carried_count} 个未完成任务到今天")
            messagebox.showinfo("顺延完成", f"已将 {carried_count} 个未完成任务顺延到今天")
        else:
            self.status_var.set("没有需要顺延的未完成任务")

    def load_notes(self):
        """加载随心记数据"""
        if self.notes_file.exists():
            try:
                with open(self.notes_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_notes(self):
        """保存随心记数据"""
        with open(self.notes_file, 'w', encoding='utf-8') as f:
            json.dump(self.notes, f, ensure_ascii=False, indent=2)

    def update_notes_list(self):
        """更新笔记列表显示（只显示最近5条）"""
        self.notes_listbox.delete(0, tk.END)
        # 显示最近5条，最新的在上面
        recent_notes = self.notes[-5:] if len(self.notes) > 5 else self.notes
        for note in reversed(recent_notes):
            time_str = note.get("created", "")[:16].replace("T", " ")
            self.notes_listbox.insert(tk.END, f"[{time_str}] {note['text']}")

    def show_all_notes(self):
        """弹窗显示全部笔记"""
        if not self.notes:
            messagebox.showinfo("随心记", "暂无笔记内容")
            return

        # 创建新窗口
        all_notes_window = tk.Toplevel(self.root)
        all_notes_window.title(f"📝 全部笔记（共 {len(self.notes)} 条）")
        all_notes_window.geometry("500x600")

        # 主框架
        main_frame = ttk.Frame(all_notes_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 笔记列表
        listbox = tk.Listbox(main_frame, width=60, height=25)
        listbox.pack(fill=tk.BOTH, expand=True)

        # 滚动条
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        listbox.config(yscrollcommand=scrollbar.set)

        # 倒序显示所有笔记（最新的在上面）
        for note in reversed(self.notes):
            time_str = note.get("created", "")[:16].replace("T", " ")
            listbox.insert(tk.END, f"[{time_str}] {note['text']}")

    def add_note(self):
        """添加笔记"""
        text = self.note_var.get().strip()
        if not text:
            return

        self.notes.append({
            "text": text,
            "created": datetime.datetime.now().isoformat()
        })

        self.save_notes()
        self.update_notes_list()
        self.note_var.set("")

    def delete_note(self):
        """删除选中笔记"""
        selection = self.notes_listbox.curselection()
        if not selection:
            return

        # 列表是反转显示的，需要转换索引
        index = len(self.notes) - 1 - selection[0]
        if 0 <= index < len(self.notes):
            del self.notes[index]
            self.save_notes()
            self.update_notes_list()

    def clear_notes(self):
        """清空所有笔记"""
        if self.notes and messagebox.askyesno("确认", "确定要清空所有笔记吗？"):
            self.notes = []
            self.save_notes()
            self.update_notes_list()

    def update_task_list(self):
        """更新任务列表显示"""
        self.task_listbox.delete(0, tk.END)
        date = self.date_var.get()
        if date in self.tasks:
            for i, task in enumerate(self.tasks[date]):
                status = "✅ " if task.get("completed", False) else "⬜ "
                self.task_listbox.insert(tk.END, f"{status}{task['text']}")
                if task.get("completed", False):
                    self.task_listbox.itemconfig(i, {'fg': 'gray'})

    def add_task(self):
        """添加任务"""
        text = self.task_var.get().strip()
        if not text:
            return

        date = self.date_var.get()
        if date not in self.tasks:
            self.tasks[date] = []

        self.tasks[date].append({
            "text": text,
            "completed": False,
            "created": datetime.datetime.now().isoformat()
        })

        self.save_tasks()
        self.update_task_list()
        self.task_var.set("")
        self.status_var.set(f"已添加任务: {text}")

    def toggle_task(self, event=None):
        """双击切换任务完成状态"""
        selection = self.task_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        date = self.date_var.get()
        if date in self.tasks and index < len(self.tasks[date]):
            self.tasks[date][index]["completed"] = not self.tasks[date][index]["completed"]
            self.save_tasks()
            self.update_task_list()

    def delete_task(self):
        """删除选中任务"""
        selection = self.task_listbox.curselection()
        if not selection:
            return

        date = self.date_var.get()
        if date in self.tasks:
            index = selection[0]
            if index < len(self.tasks[date]):
                del self.tasks[date][index]
                self.save_tasks()
                self.update_task_list()
                self.status_var.set("任务已删除")

    def mark_completed(self):
        """标记选中任务为完成"""
        selection = self.task_listbox.curselection()
        if not selection:
            return

        date = self.date_var.get()
        if date in self.tasks:
            for idx in selection:
                if idx < len(self.tasks[date]):
                    self.tasks[date][idx]["completed"] = True
            self.save_tasks()
            self.update_task_list()
            self.status_var.set("任务已标记完成")

    def clear_completed(self):
        """清除已完成任务"""
        date = self.date_var.get()
        if date in self.tasks:
            self.tasks[date] = [t for t in self.tasks[date] if not t.get("completed", False)]
            self.save_tasks()
            self.update_task_list()
            self.status_var.set("已完成任务已清除")

    def import_tasks(self):
        """导入任务清单"""
        file_path = filedialog.askopenfilename(
            title="导入任务清单",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
        )
        if not file_path:
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                imported_data = json.load(f)

            # 合并数据
            for date, tasks in imported_data.items():
                if date not in self.tasks:
                    self.tasks[date] = []
                # 避免重复
                existing_texts = [t["text"] for t in self.tasks[date]]
                for task in tasks:
                    if task["text"] not in existing_texts:
                        self.tasks[date].append(task)

            self.save_tasks()
            self.update_task_list()
            self.status_var.set(f"已导入 {len(imported_data)} 天的任务")
            messagebox.showinfo("导入成功", f"成功导入 {len(imported_data)} 天的任务")
        except Exception as e:
            messagebox.showerror("导入失败", f"导入失败: {str(e)}")

    def export_tasks(self):
        """导出任务清单"""
        file_path = filedialog.asksaveasfilename(
            title="导出任务清单",
            defaultextension=".json",
            filetypes=[("JSON文件", "*.json")]
        )
        if not file_path:
            return

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.tasks, f, ensure_ascii=False, indent=2)
            self.status_var.set(f"已导出到 {os.path.basename(file_path)}")
            messagebox.showinfo("导出成功", f"任务已导出到 {file_path}")
        except Exception as e:
            messagebox.showerror("导出失败", f"导出失败: {str(e)}")

    def setup_autostart(self):
        """设置开机自动启动"""
        try:
            # 获取当前脚本路径
            script_path = os.path.abspath(sys.argv[0])
            python_path = sys.executable

            # 创建启动脚本
            startup_dir = Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
            startup_dir.mkdir(parents=True, exist_ok=True)

            bat_path = startup_dir / "todo_app.bat"
            with open(bat_path, 'w', encoding='utf-8') as f:
                f.write(f'@echo off\nstart "" "{python_path}" "{script_path}"\n')

            self.status_var.set("已设置开机自动启动")
        except Exception as e:
            self.status_var.set(f"设置开机启动失败: {str(e)}")

    def load_reminder_setting(self):
        """读取整点提醒设置"""
        settings_file = self.data_dir / "settings.json"
        if settings_file.exists():
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                return settings.get("hourly_reminder", True)
            except:
                pass
        return True

    def save_reminder_setting(self, enabled):
        """保存整点提醒设置"""
        settings_file = self.data_dir / "settings.json"
        settings = {}
        if settings_file.exists():
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
            except:
                pass
        settings["hourly_reminder"] = enabled
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)

    def get_reminder_btn_text(self):
        """获取提醒按钮文本"""
        if self.reminder_enabled.get():
            return "整点提醒: 开"
        else:
            return "整点提醒: 关"

    def toggle_reminder(self):
        """切换整点提醒状态"""
        new_state = not self.reminder_enabled.get()
        self.reminder_enabled.set(new_state)
        self.reminder_btn.config(text=self.get_reminder_btn_text())
        self.save_reminder_setting(new_state)

        if new_state:
            self.setup_hourly_reminder_task()
            self.status_var.set("已开启整点提醒")
        else:
            self.remove_hourly_reminder_task()
            self.status_var.set("已关闭整点提醒")

    def remove_hourly_reminder_task(self):
        """删除整点提醒任务计划"""
        try:
            task_name = "TodoApp_HourlyReminder"
            ps_script = f'Unregister-ScheduledTask -TaskName "{task_name}" -Confirm:$false -ErrorAction SilentlyContinue'
            subprocess.run(
                ['powershell.exe', '-Command', ps_script],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
        except Exception as e:
            print(f"删除任务计划失败: {e}")

    def start_edge_monitor(self):
        """启动Edge浏览器检测线程"""
        monitor_thread = threading.Thread(target=self.monitor_edge, daemon=True)
        monitor_thread.start()

    def setup_hourly_reminder_task(self):
        """设置Windows任务计划程序，实现整点提醒"""
        # 如果提醒被禁用，不创建任务
        if not self.reminder_enabled.get():
            return

        try:
            reminder_script = Path(__file__).parent / "hourly_reminder.py"
            
            # 使用 pythonw.exe 避免弹出命令行窗口
            python_path = sys.executable
            if python_path.endswith('python.exe'):
                python_path = python_path[:-10] + 'pythonw.exe'

            task_name = "TodoApp_HourlyReminder"

            # 使用PowerShell创建计划任务，从00:00开始每小时重复
            ps_script = f'''
            $action = New-ScheduledTaskAction -Execute "{python_path}" -Argument "{reminder_script}"
            $trigger = New-ScheduledTaskTrigger -Once -At '00:00' -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Days 9999)
            Register-ScheduledTask -TaskName "{task_name}" -Action $action -Trigger $trigger -Force
            '''

            result = subprocess.run(
                ['powershell.exe', '-Command', ps_script],
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            if result.returncode == 0:
                self.status_var.set("已设置整点提醒")
            else:
                self.status_var.set(f"设置整点提醒失败: {result.stderr}")
        except Exception as e:
            self.status_var.set(f"设置整点提醒失败: {str(e)}")

    def monitor_edge(self):
        """监控Edge浏览器进程"""
        while True:
            try:
                edge_running = False
                for proc in psutil.process_iter(['name']):
                    try:
                        if 'msedge' in proc.info['name'].lower():
                            edge_running = True
                            break
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass

                # Edge状态变化时提醒
                if edge_running and not self.last_edge_state:
                    self.show_edge_reminder()

                self.last_edge_state = edge_running
                time.sleep(2)  # 每2秒检查一次
            except Exception as e:
                print(f"Edge监控错误: {e}")
                time.sleep(5)

    def show_edge_reminder(self):
        """显示Edge浏览器提醒"""
        today = datetime.date.today().strftime("%Y-%m-%d")
        today_tasks = self.tasks.get(today, [])
        pending_tasks = [t for t in today_tasks if not t.get("completed", False)]

        if pending_tasks:
            message = f"今天有 {len(pending_tasks)} 个待办任务:\n\n"
            for i, task in enumerate(pending_tasks[:5], 1):
                message += f"{i}. {task['text']}\n"
            if len(pending_tasks) > 5:
                message += f"... 还有 {len(pending_tasks) - 5} 个任务"

            # 在主线程中显示提醒
            self.root.after(0, lambda: messagebox.showinfo("待办提醒", message))

    def on_closing(self):
        """关闭窗口时的处理"""
        self.save_tasks()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = TodoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
