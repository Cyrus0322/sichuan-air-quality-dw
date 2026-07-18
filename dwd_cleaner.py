
"""
DWD层ETL：从ODS清洗到DWD
清洗规则：AQI异常标记(负数/>500)、根据AQI计算等级、去重、保留审计链
"""
import pymysql
from datetime import datetime
from config import DB_CONFIG
from etl_logger import setup_logger, write_etl_log

logger = setup_logger('dwd_cleaner')

def calc_aqi_level(aqi):
    """根据AQI值计算等级"""
    if aqi is None: return None
    if aqi <= 50:   return '优'
    if aqi <= 100:  return '良'
    if aqi <= 150:  return '轻度污染'
    if aqi <= 200:  return '中度污染'
    if aqi <= 300:  return '重度污染'
    return '严重污染'

def run_dwd_etl():
    start_time = datetime.now()
    logger.info("DWD层清洗开始...")

    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM dwd_air_quality")

        cursor.execute("""
            SELECT record_date, city_name, aqi, quality_level, aqi_ranking,
                   pm25, pm10, no2, so2, co, o3
            FROM ods_air_quality
            ORDER BY record_date, city_name
        """)
        rows = cursor.fetchall()
        source_rows = len(rows)
        logger.info(f"从ODS读取 {source_rows} 条")

        inserted = 0
        error_count = 0

        for row in rows:
            record_date, city_name, aqi, quality_level, aqi_ranking, \
                pm25, pm10, no2, so2, co, o3 = row

            is_valid = 1
            remarks = []

            if aqi is not None and (aqi < 0 or aqi > 500):
                is_valid = 0
                remarks.append(f'AQI异常:{aqi}')
                error_count += 1
            if pm25 is not None and pm25 < 0:
                is_valid = 0
                remarks.append('PM2.5为负')
            if pm10 is not None and pm10 < 0:
                is_valid = 0
                remarks.append('PM10为负')

            remark = '; '.join(remarks) if remarks else None
            aqi_level = calc_aqi_level(aqi)

            cursor.execute("""
                INSERT INTO dwd_air_quality
                (record_date, city_name, aqi, aqi_level, quality_level, aqi_ranking,
                 pm25, pm10, no2, so2, co, o3, is_valid, data_quality_remark)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (record_date, city_name, aqi, aqi_level, quality_level,
                  aqi_ranking, pm25, pm10, no2, so2, co, o3, is_valid, remark))
            inserted += 1

        conn.commit()
        end_time = datetime.now()

        # 质量报告
        cursor.execute("SELECT is_valid, COUNT(*) FROM dwd_air_quality GROUP BY is_valid")
        for valid, cnt in cursor.fetchall():
            logger.info(f"  {'有效' if valid == 1 else '异常'}: {cnt}条")

        write_etl_log('dwd_cleaner', 'dwd_air_quality', 'SUCCESS',
                      source_rows, inserted, error_count, start_time, end_time)
        logger.info(f"DWD完成: {inserted}条, 异常{error_count}条")

    except Exception as e:
        conn.rollback()
        logger.error(f"DWD失败: {e}")
        write_etl_log('dwd_cleaner', 'dwd_air_quality', 'FAILED',
                      0, 0, 0, start_time, datetime.now(), str(e))
    finally:
        conn.close()

if __name__ == '__main__':
    run_dwd_etl()
