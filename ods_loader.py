
"""
ODS层ETL：将爬虫输出的CSV加载到 ods_air_quality 表
CSV列：日期, 城市, AQI指数, 质量等级, 当天AQI排名, PM2.5, PM10, NO2, SO2, CO, O3
"""
import csv
import pymysql
from datetime import datetime
from config import DB_CONFIG, CSV_FILE
from etl_logger import setup_logger, write_etl_log

logger = setup_logger('ods_loader')

def load_csv_to_ods():
    start_time = datetime.now()
    logger.info("ODS层入库开始...")

    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        with open(CSV_FILE, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        source_rows = len(rows)
        logger.info(f"读取CSV: {source_rows} 行")

        inserted = 0
        skipped = 0

        for row in rows:
            try:
                cursor.execute("""
                    INSERT IGNORE INTO ods_air_quality
                    (record_date, city_name, aqi, quality_level, aqi_ranking,
                     pm25, pm10, no2, so2, co, o3)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    row['日期'], row['城市'],
                    int(row['AQI指数']) if row.get('AQI指数') else None,
                    row.get('质量等级'),
                    int(row['当天AQI排名']) if row.get('当天AQI排名') else None,
                    float(row['PM2.5']) if row.get('PM2.5') else None,
                    float(row['PM10']) if row.get('PM10') else None,
                    float(row['NO2']) if row.get('NO2') else None,
                    float(row['SO2']) if row.get('SO2') else None,
                    float(row['CO']) if row.get('CO') else None,
                    float(row['O3']) if row.get('O3') else None,
                ))
                if cursor.rowcount > 0:
                    inserted += 1
                else:
                    skipped += 1
            except Exception as e:
                logger.warning(f"行插入失败 [{row.get('日期')} {row.get('城市')}]: {e}")

        conn.commit()

        # 验证
        cursor.execute("""
            SELECT COUNT(*), COUNT(DISTINCT city_name),
                   MIN(record_date), MAX(record_date)
            FROM ods_air_quality
        """)
        total, cities, min_date, max_date = cursor.fetchone()
        logger.info(f"ODS验证: {total}条, {cities}个城市, {min_date} ~ {max_date}")

        end_time = datetime.now()
        write_etl_log('ods_loader', 'ods_air_quality', 'SUCCESS',
                      source_rows, inserted, skipped, start_time, end_time)
        logger.info(f"完成: 插入{inserted}条, 跳过{skipped}条(重复)")

    except Exception as e:
        conn.rollback()
        logger.error(f"ODS失败: {e}")
        write_etl_log('ods_loader', 'ods_air_quality', 'FAILED',
                      0, 0, 0, start_time, datetime.now(), str(e))
    finally:
        conn.close()

if __name__ == '__main__':
    load_csv_to_ods()
