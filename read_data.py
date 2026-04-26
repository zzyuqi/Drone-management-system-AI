# -*- coding: utf-8 -*-
import pandas as pd
import os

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
    print(f'=== {f} ===')
    try:
        df = pd.read_excel(path)
        print('列名:', list(df.columns))
        print('行数:', len(df))
        print(df.head(3).to_string())
        print()
    except Exception as e:
        print(f'Error: {e}')
        print()
