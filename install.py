from pathlib import Path
import tkinter as tk
from tkinter import filedialog,messagebox
import sys,subprocess,os
root=tk.Tk()
root.withdraw()
folder=filedialog.askdirectory(title='VMAX 1.8.1｜選擇工作專案根目錄')
def run(action):
    result=subprocess.run([sys.executable,str(Path(__file__).with_name('vmax.py')),action,folder],
        env=dict(os.environ,PYTHONIOENCODING='utf-8'),capture_output=True,encoding='utf8')
    if result.returncode:
        messagebox.showerror('執行失敗',result.stdout+result.stderr)
        raise SystemExit(1)
    return result.stdout
if folder and messagebox.askyesno('更新 .agents/skills？',run('check')):
    messagebox.showinfo('安裝結果',run('install'))
