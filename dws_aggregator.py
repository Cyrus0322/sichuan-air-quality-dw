
"""
DWS层ETL：从DWD生成月度/季度/年度汇总
全部用SQL聚合，不依赖Python计算
"""
import pymysql
from datetime import datetime
from config import DB_CONFIG
from etl_logger import setup_logger, write_etl_log

logger = setup_logger('dws_aggregator')

def run_dws_etl():
    start_time = datetime.now()
    logger.info("DWS层汇总开始...")

    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        # ===== 月度汇总 =====
        cursor.execute("DELETE FROM dws_city_monthly")
        cursor.execute("""
            INSERT INTO dws_city_monthly
            (stat_year, stat_month, city_name, avg_aqi, max_aqi, min_aqi,
             avg_pm25, avg_pm10, avg_so2, avg_no2, avg_co, avg_o3,
             total_days, good_days, pollution_days, good_rate)
            SELECT
                YEAR(record_date), MONTH(record_date), city_name,
                ROUND(AVG(aqi), 2), MAX(aqi), MIN(aqi),
                ROUND(AVG(pm25), 2), ROUND(AVG(pm10), 2),
                ROUND(AVG(so2), 2), ROUND(AVG(no2), 2),
                ROUND(AVG(co), 2), ROUND(AVG(o3), 2),
                COUNT(*),
                SUM(CASE WHEN aqi <= 100 THEN 1 ELSE 0 END),
                SUM(CASE WHEN aqi > 100 THEN 1 ELSE 0 END),
                ROUND(SUM(CASE WHEN aqi <= 100 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2)
            FROM dwd_air_quality WHERE is_valid = 1
            GROUP BY YEAR(record_date), MONTH(record_date), city_name
        """)
        logger.info(f"  月度汇总: {cursor.rowcount} 条")

        # ===== 季度汇总 =====
        cursor.execute("DELETE FROM dws_city_quarterly")
        cursor.execute("""
            INSERT INTO dws_city_quarterly
            (stat_year, stat_quarter, city_name, avg_aqi, avg_pm25, avg_pm10,
             total_days, good_days, good_rate)
            SELECT YEAR(record_date), QUARTER(record_date), city_name,
                ROUND(AVG(aqi), 2), ROUND(AVG(pm25), 2), ROUND(AVG(pm10), 2),
                COUNT(*),
                SUM(CASE WHEN aqi <= 100 THEN 1 ELSE 0 END),
                ROUND(SUM(CASE WHEN aqi <= 100 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2)
            FROM dwd_air_quality WHERE is_valid = 1
            GROUP BY YEAR(record_date), QUARTER(record_date), city_name
        """)
        logger.info(f"  季度汇总: {cursor.rowcount} 条")

        # ===== 年度汇总 =====
        cursor.execute("DELETE FROM dws_city_yearly")
        cursor.execute("""
            INSERT INTO dws_city_yearly
            (stat_year, city_name, avg_aqi, max_aqi, min_aqi,
             avg_pm25, avg_pm10, total_days, good_days, pollution_days,
             good_rate, heavy_pollution_days)
            SELECT YEAR(record_date), city_name,
                ROUND(AVG(aqi), 2), MAX(aqi), MIN(aqi),
                ROUND(AVG(pm25), 2), ROUND(AVG(pm10), 2),
                COUNT(*),
                SUM(CASE WHEN aqi <= 100 THEN 1 ELSE 0 END),
                SUM(CASE WHEN aqi > 100 THEN 1 ELSE 0 END),
                ROUND(SUM(CASE WHEN aqi <= 100 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2),
                SUM(CASE WHEN aqi > 200 THEN 1 ELSE 0 END)
            FROM dwd_air_quality WHERE is_valid = 1
            GROUP BY YEAR(record_date), city_name
        """)
        logger.info(f"  年度汇总: {cursor.rowcount} 条")

        conn.commit()
        end_time = datetime.now()
        write_etl_log('dws_aggregator', 'dws_*', 'SUCCESS',
                      0, 0, 0, start_time, end_time)
        logger.info("DWS层完成")

    except Exception as e:
        conn.rollback()
        logger.error(f"DWS失败: {e}")
        write_etl_log('dws_aggregator', 'dws_*', 'FAILED',
                      0, 0, 0, start_time, datetime.now(), str(e))
    finally:
        conn.close()

if __name__ == '__main__':
    run_dws_etl()
