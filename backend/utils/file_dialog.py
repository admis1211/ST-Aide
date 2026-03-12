# 文件对话框工具类
import tkinter as tk
from tkinter import filedialog
import os

def select_csv_file():
    """调用系统对话框选择CSV文件
    Returns:
        tuple: (是否成功, 路径/错误信息)
    """
    root = None
    try:
        # 关键修复1：强制创建独立窗口，避免被软件主窗口遮挡
        root = tk.Tk()
        root.withdraw()  # 隐藏主窗口
        # 加强置顶逻辑：确保对话框在所有窗口最上层
        root.attributes('-topmost', True)
        root.update_idletasks()  # 立即刷新窗口状态

        file_path = filedialog.askopenfilename(
            title="选择CSV文件",
            filetypes=[("CSV Files", "*.csv")],
            initialdir=os.getcwd(),
            # 关键修复2：设置对话框图标（若软件有自定义图标，可补充路径）
            # iconbitmap="path/to/your/icon.ico"
        )

        if not file_path:
            # 明确标记“用户主动取消”，方便前端判断
            return (False, "用户取消选择CSV文件")
        return (True, file_path)

    except Exception as e:
        error_msg = f"CSV文件选择失败：{str(e)}"
        print(error_msg)  # 新增：打印错误日志，方便排查（如权限问题）
        return (False, error_msg)
    finally:
        # 关键修复3：无论成功/失败，都销毁tkinter窗口，释放资源
        if root:
            root.destroy()

def save_excel_file(default_name="converted"):
    """调用系统对话框选择Excel保存路径
    Args:
        default_name: 默认文件名（不含扩展名）
    Returns:
        tuple: (是否成功, 路径/错误信息)
    """
    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        root.update_idletasks()

        save_path = filedialog.asksaveasfilename(
            title="保存Excel文件",
            defaultextension=".xlsx",
            filetypes=[("Excel 2007+", "*.xlsx"), ("Excel 97-2003", "*.xls")],
            initialfile=default_name,
            initialdir=os.getcwd()
        )

        if not save_path:
            return (False, "用户取消选择保存路径")
        return (True, save_path)

    except Exception as e:
        error_msg = f"Excel保存路径选择失败：{str(e)}"
        print(error_msg)
        return (False, error_msg)
    finally:
        if root:
            root.destroy()