# -*- coding: utf-8 -*-
import sys
import os

print("Python:", sys.executable)
print("Python version:", sys.version)

try:
    import pandas as pd
    print("pandas imported successfully")
    print("pandas version:", pd.__version__)
except ImportError as e:
    print("pandas import error:", e)
    sys.exit(1)

data_dir = r"D:\pycharm\pro\PythonProjectled\AI\数据"

files = [
    '无人机品牌型号.xls',
    '无人机档案主.xls',
    '维修保养记录.xls',
    '飞行记录日志.xls',
    '飞手_驾驶员管理.xls'
]

for f in files:
    path = os.path.join(data_dir, f)
    print(f'\n=== {f} ===')
    if not os.path.exists(path):
        print('File not found!')
        continue
    try:
        df = pd.read_excel(path)
        print('Columns:', list(df.columns))
        print('Row count:', len(df))
        print('First 3 rows:')
        print(df.head(3).to_string())
    except Exception as e:
        print(f'Error reading {f}: {e}')
