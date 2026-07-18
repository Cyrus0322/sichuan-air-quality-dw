
"""ETL日志记录 —— 同时输出到控制台、文件、数据库"""
import logging
import pymysql
from datetime import datetime
from config import DB_CONFIG, LOG_DIR
import os

def setup_logger(task_name):
    logger = logging.getLogger(task_name)
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    # 控制台
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s',
                                      datefmt='%H:%M:%S'))
    logger.addHandler(ch)

    # 文件
    log_file = os.path.join(LOG_DIR, f"{task_name}_{datetime.now().strftime('%Y%m%d')}.log")
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    logger.addHandler(fh)

    return logger

def write_etl_log(task_name, target_table, status, source_rows=0,
                  target_rows=0, error_rows=0, start_time=None,
                  end_time=None, remark=''):
    conn = pymysql.connect(**DB_CONFIG)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO etl_log (task_name, target_table, status,
                source_rows, target_rows, error_rows, start_time, end_time, remark)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (task_name, target_table, status, source_rows, target_rows,
              error_rows, start_time, end_time, remark))
        conn.commit()
    except Exception as e:
        print(f"写ETL日志失败: {e}")
    finally:
        conn.close()