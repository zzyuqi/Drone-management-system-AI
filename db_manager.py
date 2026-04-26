# -*- coding: utf-8 -*-
"""
数据库管理模块
负责SQLite数据库的创建、数据加载和查询
"""
import sqlite3
import pandas as pd
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class TableSchema:
    """表结构描述"""
    name: str
    chinese_name: str
    columns: List[Dict[str, str]]
    description: str


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, db_path: str = "drone_knowledge.db"):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self._connect()
        self._init_tables()
        self._load_data_if_empty()

    def _connect(self):
        """连接数据库"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    def _init_tables(self):
        """初始化表结构"""
        cursor = self.conn.cursor()

        # 飞手表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drone_pilot (
                id INTEGER PRIMARY KEY,
                pilot_code TEXT,
                pilot_name TEXT,
                gender TEXT,
                phone TEXT,
                id_card TEXT,
                license_number TEXT,
                license_level TEXT,
                license_expire TEXT,
                status TEXT,
                dept_id INTEGER,
                user_id INTEGER,
                total_flight_time INTEGER,
                total_flight_count INTEGER,
                remark TEXT
            )
        """)

        # 无人机档案表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drone_info (
                id INTEGER PRIMARY KEY,
                drone_code TEXT,
                drone_name TEXT,
                model_id INTEGER,
                serial_number TEXT,
                purchase_date TEXT,
                purchase_price REAL,
                status TEXT,
                storage_location TEXT,
                dept_id INTEGER,
                total_flight_time INTEGER,
                total_flight_count INTEGER,
                last_maintain_date TEXT,
                next_maintain_date TEXT,
                image_url TEXT,
                remark TEXT
            )
        """)

        # 无人机型号表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drone_model (
                id INTEGER PRIMARY KEY,
                model_name TEXT,
                brand TEXT,
                category TEXT,
                payload REAL,
                range_km REAL,
                status TEXT
            )
        """)

        # 飞行记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drone_flight_log (
                id INTEGER PRIMARY KEY,
                task_id INTEGER,
                drone_id INTEGER,
                pilot_id INTEGER,
                takeoff_time TEXT,
                landing_time TEXT,
                duration INTEGER,
                distance REAL,
                max_altitude REAL,
                max_speed REAL,
                battery_start INTEGER,
                battery_end INTEGER,
                result TEXT,
                exception_desc TEXT,
                remark TEXT
            )
        """)

        # 维修保养表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drone_maintenance (
                id INTEGER PRIMARY KEY,
                maintenance_code TEXT,
                drone_id INTEGER,
                maintenance_type TEXT,
                description TEXT,
                cost REAL,
                status TEXT,
                maintain_date TEXT,
                next_date TEXT
            )
        """)

        # 飞行任务表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drone_task (
                id INTEGER PRIMARY KEY,
                task_code TEXT,
                task_name TEXT,
                task_type TEXT,
                area TEXT,
                status TEXT,
                approve_status TEXT,
                start_time TEXT,
                end_time TEXT
            )
        """)

        self.conn.commit()

    def _load_data_if_empty(self):
        """如果数据库为空，从Excel加载数据"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM drone_pilot")
        count = cursor.fetchone()[0]

        if count == 0:
            self._load_all_data()
        else:
            print(f"数据库已存在数据，共 {count} 条飞手记录")

    def _load_all_data(self):
        """从Excel文件加载所有数据"""
        data_dir = r"D:\pycharm\pro\PythonProjectled\AI\数据"

        # 列名映射：Excel列名 -> 数据库列名
        column_mappings = {
            'drone_pilot': {
                '飞手ID': 'id',
                '飞手编号': 'pilot_code',
                '飞手姓名': 'pilot_name',
                '性别（0男 1女）': 'gender',
                '联系电话': 'phone',
                '身份证号': 'id_card',
                '无人机驾驶执照编号': 'license_number',
                '执照等级（1视距内 2超视距 3教员）': 'license_level',
                '执照有效期': 'license_expire',
                '状态（0停用 1在职 2离职）': 'status',
                '所属部门ID': 'dept_id',
                '关联系统用户ID（sys_user）': 'user_id',
                '累计飞行时长(分钟)': 'total_flight_time',
                '累计飞行次数': 'total_flight_count',
                '备注': 'remark'
            },
            'drone_info': {
                '无人机ID': 'id',
                '无人机编号（唯一）': 'drone_code',
                '无人机名称': 'drone_name',
                '型号ID': 'model_id',
                '出厂序列号': 'serial_number',
                '购入日期': 'purchase_date',
                '购入价格(元)': 'purchase_price',
                '状态（0停用 1待机 2飞行中 3维修中 4报废）': 'status',
                '存放位置': 'storage_location',
                '所属部门ID（关联sys_dept）': 'dept_id',
                '累计飞行时长(分钟)': 'total_flight_time',
                '累计飞行次数': 'total_flight_count',
                '最近维保日期': 'last_maintain_date',
                '下次维保日期': 'next_maintain_date',
                '备注': 'remark'
            },
            'drone_model': {
                '型号ID': 'id',
                '品牌（大疆/极飞/道通）': 'brand',
                '型号名称': 'model_name',
                '类别（1消费级 2工业级 3军用级）': 'category',
                '最大载重(kg)': 'payload',
                '最大续航(分钟)': 'range_km',
                '最大飞行高度(m)': 'max_altitude',
                '备注': 'remark'
            },
            'drone_flight_log': {
                '日志ID': 'id',
                '关联任务ID': 'task_id',
                '无人机ID': 'drone_id',
                '飞手ID': 'pilot_id',
                '起飞时间': 'takeoff_time',
                '降落时间': 'landing_time',
                '飞行时长(分钟)': 'duration',
                '飞行距离(km)': 'distance',
                '最大飞行高度(m)': 'max_altitude',
                '最大飞行速度(m/s)': 'max_speed',
                '起飞电量(%)': 'battery_start',
                '降落电量(%)': 'battery_end',
                '飞行结果（1正常 2异常 3紧急降落）': 'result',
                '异常描述': 'exception_desc',
                '备注': 'remark'
            },
            'drone_maintenance': {
                '维保ID': 'id',
                '维保编号': 'maintenance_code',
                '无人机ID': 'drone_id',
                '维保类型（1定期保养 2故障维修 3配件更换 4大修 5年检）': 'maintenance_type',
                '状态（0待处理 1处理中 2已完成 3暂停）': 'status',
                '故障/保养描述': 'description',
                '维修/保养内容': 'maintenance_content',
                '更换配件清单': 'parts_list',
                '配件费用(元)': 'parts_cost',
                '人工费用(元)': 'labor_cost',
                '总费用(元)': 'total_cost',
                '维修人员': 'maintainer',
                '维修机构': 'maintenance_org',
                '开始日期': 'start_date',
                '完成日期': 'end_date',
                '下次维保日期': 'next_date',
                '备注': 'remark'
            }
        }

        excel_files = {
            'drone_pilot': '飞手_驾驶员管理.xls',
            'drone_info': '无人机档案主.xls',
            'drone_model': '无人机品牌型号.xls',
            'drone_flight_log': '飞行记录日志.xls',
            'drone_maintenance': '维修保养记录.xls',
        }

        for table_name, filename in excel_files.items():
            path = os.path.join(data_dir, filename)
            if os.path.exists(path):
                try:
                    df = pd.read_excel(path)
                    # 清理列名
                    df.columns = [col.strip() if isinstance(col, str) else col for col in df.columns]

                    # 重命名列
                    mapping = column_mappings.get(table_name, {})
                    df = df.rename(columns=mapping)

                    # 只保留映射后的列
                    cols_to_keep = list(mapping.values())
                    df = df[[col for col in cols_to_keep if col in df.columns]]

                    df.to_sql(table_name, self.conn, if_exists='replace', index=False)
                    print(f"已加载 {filename} -> {table_name}, {len(df)} 行")
                except Exception as e:
                    print(f"加载 {filename} 失败: {e}")
            else:
                print(f"文件不存在: {path}")

        # 从SQL文件加载任务数据
        task_sql_path = os.path.join(data_dir, 'sql2', 'drone_task.sql')
        if os.path.exists(task_sql_path):
            with open(task_sql_path, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            # 解析INSERT语句
            for line in sql_content.strip().split('\n'):
                if line.startswith('INSERT'):
                    try:
                        self.conn.execute(line)
                    except:
                        pass
            self.conn.commit()
            print("已从SQL文件加载任务数据")

    def execute_query(self, sql: str) -> List[Dict[str, Any]]:
        """
        执行SQL查询

        Args:
            sql: SQL语句

        Returns:
            查询结果列表
        """
        cursor = self.conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))

        return results

    def get_schema(self) -> List[TableSchema]:
        """获取数据库Schema描述"""
        return [
            TableSchema(
                name="drone_pilot",
                chinese_name="飞手管理",
                columns=[
                    {"name": "id", "type": "INTEGER", "description": "飞手ID"},
                    {"name": "pilot_code", "type": "TEXT", "description": "飞手编号"},
                    {"name": "pilot_name", "type": "TEXT", "description": "飞手姓名"},
                    {"name": "gender", "type": "TEXT", "description": "性别: 0=男, 1=女"},
                    {"name": "phone", "type": "TEXT", "description": "联系电话"},
                    {"name": "id_card", "type": "TEXT", "description": "身份证号"},
                    {"name": "license_number", "type": "TEXT", "description": "CAAC执照编号"},
                    {"name": "license_level", "type": "TEXT", "description": "执照等级: 1视距内, 2超视距, 3教员"},
                    {"name": "license_expire", "type": "TEXT", "description": "执照有效期"},
                    {"name": "status", "type": "TEXT", "description": "状态: 0停用 1在职 2离职"},
                    {"name": "total_flight_time", "type": "INTEGER", "description": "累计飞行时长(分钟)"},
                    {"name": "total_flight_count", "type": "INTEGER", "description": "累计飞行架次"},
                ],
                description="存储飞手/驾驶员的基本信息、执照和飞行时长统计"
            ),
            TableSchema(
                name="drone_info",
                chinese_name="无人机档案",
                columns=[
                    {"name": "id", "type": "INTEGER", "description": "无人机ID"},
                    {"name": "drone_code", "type": "TEXT", "description": "无人机编号(唯一)"},
                    {"name": "drone_name", "type": "TEXT", "description": "无人机名称"},
                    {"name": "model_id", "type": "INTEGER", "description": "型号ID"},
                    {"name": "serial_number", "type": "TEXT", "description": "出厂序列号"},
                    {"name": "purchase_date", "type": "TEXT", "description": "购入日期"},
                    {"name": "purchase_price", "type": "REAL", "description": "购入价格(元)"},
                    {"name": "status", "type": "TEXT", "description": "状态: 0停用 1待机 2飞行中 3维修中 4报废"},
                    {"name": "storage_location", "type": "TEXT", "description": "存放位置"},
                    {"name": "total_flight_time", "type": "INTEGER", "description": "累计飞行时长(分钟)"},
                    {"name": "total_flight_count", "type": "INTEGER", "description": "累计飞行架次"},
                    {"name": "last_maintain_date", "type": "TEXT", "description": "最近维保日期"},
                    {"name": "next_maintain_date", "type": "TEXT", "description": "下次维保日期"},
                ],
                description="存储无人机的基本信息、状态和维保记录"
            ),
            TableSchema(
                name="drone_model",
                chinese_name="无人机型号",
                columns=[
                    {"name": "id", "type": "INTEGER", "description": "型号ID"},
                    {"name": "brand", "type": "TEXT", "description": "品牌: 大疆/极飞/道通"},
                    {"name": "model_name", "type": "TEXT", "description": "型号名称"},
                    {"name": "category", "type": "TEXT", "description": "类别: 1消费级 2工业级 3军用级"},
                    {"name": "payload", "type": "REAL", "description": "最大载重(kg)"},
                    {"name": "range_km", "type": "REAL", "description": "最大续航(分钟)"},
                    {"name": "max_altitude", "type": "REAL", "description": "最大飞行高度(m)"},
                ],
                description="存储无人机型号配置信息"
            ),
            TableSchema(
                name="drone_flight_log",
                chinese_name="飞行记录",
                columns=[
                    {"name": "id", "type": "INTEGER", "description": "日志ID"},
                    {"name": "task_id", "type": "INTEGER", "description": "关联任务ID"},
                    {"name": "drone_id", "type": "INTEGER", "description": "无人机ID"},
                    {"name": "pilot_id", "type": "INTEGER", "description": "飞手ID"},
                    {"name": "takeoff_time", "type": "TEXT", "description": "起飞时间"},
                    {"name": "landing_time", "type": "TEXT", "description": "降落时间"},
                    {"name": "duration", "type": "INTEGER", "description": "飞行时长(分钟)"},
                    {"name": "distance", "type": "REAL", "description": "飞行距离(km)"},
                    {"name": "max_altitude", "type": "REAL", "description": "最大飞行高度(m)"},
                    {"name": "max_speed", "type": "REAL", "description": "最大飞行速度(m/s)"},
                    {"name": "battery_start", "type": "INTEGER", "description": "起飞电量(%)"},
                    {"name": "battery_end", "type": "INTEGER", "description": "降落电量(%)"},
                    {"name": "result", "type": "TEXT", "description": "飞行结果: 1正常 2异常 3紧急降落"},
                ],
                description="存储每次飞行的详细记录"
            ),
            TableSchema(
                name="drone_maintenance",
                chinese_name="维修保养",
                columns=[
                    {"name": "id", "type": "INTEGER", "description": "维保ID"},
                    {"name": "maintenance_code", "type": "TEXT", "description": "维保编号"},
                    {"name": "drone_id", "type": "INTEGER", "description": "无人机ID"},
                    {"name": "maintenance_type", "type": "TEXT", "description": "维保类型: 1定期保养 2故障维修 3配件更换 4大修 5年检"},
                    {"name": "status", "type": "TEXT", "description": "状态: 0待处理 1处理中 2已完成 3暂停"},
                    {"name": "description", "type": "TEXT", "description": "故障/保养描述"},
                    {"name": "maintenance_content", "type": "TEXT", "description": "维修/保养内容"},
                    {"name": "parts_cost", "type": "REAL", "description": "配件费用(元)"},
                    {"name": "labor_cost", "type": "REAL", "description": "人工费用(元)"},
                    {"name": "total_cost", "type": "REAL", "description": "总费用(元)"},
                    {"name": "maintainer", "type": "TEXT", "description": "维修人员"},
                    {"name": "maintenance_org", "type": "TEXT", "description": "维修机构"},
                    {"name": "start_date", "type": "TEXT", "description": "开始日期"},
                    {"name": "end_date", "type": "TEXT", "description": "完成日期"},
                    {"name": "next_date", "type": "TEXT", "description": "下次维保日期"},
                ],
                description="存储无人机维修保养记录"
            ),
            TableSchema(
                name="drone_task",
                chinese_name="飞行任务",
                columns=[
                    {"name": "id", "type": "INTEGER", "description": "主键ID"},
                    {"name": "task_code", "type": "TEXT", "description": "任务编号"},
                    {"name": "task_name", "type": "TEXT", "description": "任务名称"},
                    {"name": "task_type", "type": "TEXT", "description": "任务类型: 电力巡检/农业植保/测绘建模/安保巡逻"},
                    {"name": "area", "type": "TEXT", "description": "作业区域"},
                    {"name": "status", "type": "TEXT", "description": "状态: 0=待审批, 1=执行中, 2=已完成"},
                    {"name": "approve_status", "type": "TEXT", "description": "审批状态"},
                    {"name": "start_time", "type": "TEXT", "description": "开始时间"},
                    {"name": "end_time", "type": "TEXT", "description": "结束时间"},
                ],
                description="存储飞行任务计划信息"
            ),
        ]

    def get_schema_sql(self) -> str:
        """生成Schema描述SQL（供AI理解数据库结构）"""
        schemas = self.get_schema()
        lines = ["【数据库Schema】", "数据库: SQLite (drone_knowledge.db)", ""]

        for schema in schemas:
            lines.append(f"表名: {schema.name} ({schema.chinese_name})")
            lines.append(f"说明: {schema.description}")
            lines.append("字段:")
            for col in schema.columns:
                lines.append(f"  - {col['name']} ({col['type']}): {col['description']}")
            lines.append("")

        return "\n".join(lines)

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def query_by_example(self, table: str, conditions: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        根据条件查询表

        Args:
            table: 表名
            conditions: 查询条件字典

        Returns:
            查询结果
        """
        where_clauses = []
        params = []
        for key, value in conditions.items():
            where_clauses.append(f"{key} = ?")
            params.append(value)

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        sql = f"SELECT * FROM {table} WHERE {where_sql}"

        return self.execute_query(sql)


# 全局数据库实例
_db: Optional[DatabaseManager] = None


def get_database() -> DatabaseManager:
    """获取或创建数据库实例"""
    global _db
    if _db is None:
        _db = DatabaseManager()
    return _db
