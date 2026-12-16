from pathlib import Path
import sys,subprocess,os
try:
    import tkinter as tk
    from tkinter import filedialog,messagebox
except ImportError:
    raise SystemExit('缺少 Tk，請改用 python vmax.py install "PROJECT"')
try:
    root=tk.Tk()
except tk.TclError:
    raise SystemExit('沒有可用桌面，請改用 python vmax.py install "PROJECT"')
root.withdraw()
folder=filedialog.askdirectory(title='VMAX 1.9.1｜選擇工作專案根目錄')
def run(action):
    result=subprocess.run([sys.executable,str(Path(__file__).with_name('vmax.py')),action,folder],
        env=dict(os.environ,PYTHONIOENCODING='utf-8'),capture_output=True,encoding='utf8')
    if result.returncode:
        messagebox.showerror('執行失敗',result.stdout+result.stderr)
        raise SystemExit(1)
    return result.stdout
if folder and messagebox.askyesno('更新 .agents/skills？',run('check')):
    messagebox.showinfo('安裝結果',run('install'))
