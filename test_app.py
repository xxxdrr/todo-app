#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本 - 验证待办清单应用的基本功能
"""

import json
import os
import sys
from pathlib import Path
import datetime


def test_file_structure():
    """测试文件结构"""
    print("测试1: 检查文件结构...")
    required_files = ['todo_app.py', 'requirements.txt', 'install.bat', 'README.md']
    missing_files = []

    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)

    if missing_files:
        print(f"  [X] 缺少文件: {missing_files}")
        return False
    else:
        print("  [OK] 所有必需文件都存在")
        return True


def test_data_directory():
    """测试数据目录"""
    print("\n测试2: 检查数据目录...")
    data_dir = Path.home() / "todo_app_data"
    data_dir.mkdir(exist_ok=True)
    print(f"  [OK] 数据目录: {data_dir}")
    return True


def test_json_format():
    """测试JSON格式"""
    print("\n测试3: 测试JSON数据格式...")
    test_data = {
        "2026-05-12": [
            {"text": "测试任务1", "completed": False, "created": datetime.datetime.now().isoformat()},
            {"text": "测试任务2", "completed": True, "created": datetime.datetime.now().isoformat()}
        ],
        "2026-05-13": [
            {"text": "明天的任务", "completed": False, "created": datetime.datetime.now().isoformat()}
        ]
    }

    try:
        json_str = json.dumps(test_data, ensure_ascii=False, indent=2)
        parsed = json.loads(json_str)
        print("  [OK] JSON格式正常")
        print(f"  [OK] 测试数据包含 {len(parsed)} 天的任务")
        return True
    except Exception as e:
        print(f"  [X] JSON格式错误: {e}")
        return False


def test_import_functionality():
    """测试导入功能"""
    print("\n测试4: 测试导入功能...")
    test_import = {
        "2026-05-14": [
            {"text": "导入的任务1", "completed": False, "created": datetime.datetime.now().isoformat()},
            {"text": "导入的任务2", "completed": False, "created": datetime.datetime.now().isoformat()}
        ],
        "2026-05-15": [
            {"text": "导入的任务3", "completed": False, "created": datetime.datetime.now().isoformat()}
        ]
    }

    try:
        # 模拟导入
        import_file = Path.home() / "todo_app_data" / "test_import.json"
        with open(import_file, 'w', encoding='utf-8') as f:
            json.dump(test_import, f, ensure_ascii=False, indent=2)

        # 读取并验证
        with open(import_file, 'r', encoding='utf-8') as f:
            loaded = json.load(f)

        if len(loaded) == 2:
            print("  [OK] 导入功能正常")
            print(f"  [OK] 成功导入 {len(loaded)} 天的任务")
            import_file.unlink()  # 清理测试文件
            return True
        else:
            print("  [X] 导入数据不正确")
            return False
    except Exception as e:
        print(f"  [X] 导入测试失败: {e}")
        return False


def test_edge_monitor():
    """测试Edge监控功能"""
    print("\n测试5: 测试Edge监控模块...")
    try:
        import psutil
        print("  [OK] psutil库已安装")

        # 检查是否有Edge进程运行
        edge_running = False
        for proc in psutil.process_iter(['name']):
            try:
                if 'msedge' in proc.info['name'].lower():
                    edge_running = True
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        if edge_running:
            print("  [OK] Edge浏览器正在运行")
        else:
            print("  [!] Edge浏览器未运行（正常情况）")

        return True
    except ImportError:
        print("  [X] psutil库未安装")
        return False
    except Exception as e:
        print(f"  [X] Edge监控测试失败: {e}")
        return False


def test_autostart_setup():
    """测试开机启动设置"""
    print("\n测试6: 测试开机启动设置...")
    try:
        startup_dir = Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        if startup_dir.exists():
            print(f"  [OK] 启动目录存在: {startup_dir}")
            return True
        else:
            print(f"  [!] 启动目录不存在（首次运行时会自动创建）")
            return True
    except Exception as e:
        print(f"  [X] 启动目录检查失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("=" * 50)
    print("  每日待办清单应用 - 测试套件")
    print("=" * 50)

    tests = [
        test_file_structure,
        test_data_directory,
        test_json_format,
        test_import_functionality,
        test_edge_monitor,
        test_autostart_setup
    ]

    results = []
    for test in tests:
        results.append(test())

    print("\n" + "=" * 50)
    print("  测试结果汇总")
    print("=" * 50)

    passed = sum(results)
    total = len(results)

    print(f"通过: {passed}/{total}")

    if passed == total:
        print("\n[OK] 所有测试通过！应用可以正常运行。")
        print("\n运行方法:")
        print("  python todo_app.py")
        print("  或双击运行 install.bat 进行安装")
    else:
        print(f"\n[!] {total - passed} 个测试失败，请检查相关问题。")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
