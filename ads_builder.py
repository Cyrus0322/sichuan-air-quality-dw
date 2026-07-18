
"""
ADS层ETL：城市排名、污染特征分析、同比环比趋势
核心使用窗口函数 RANK / LAG
"""
import pymysql
from datetime import datetime
from config import DB_CONFIG
from etl_logger import setup_logger, write_etl_log

logger = setup_logger('ads_builder')

def run_ads_etl():
    start_time = datetime.now()
    logger.info("ADS层指标计算开始...")

    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        # ===== 1. 城市年度排名 =====
        cursor.execute("DELETE FROM ads_city_ranking")
        cursor.execute("""
            INSERT INTO ads_city_ranking (stat_year, city_name, avg_aqi, good_rate, ranking)
            SELECT stat_year, city_name, avg_aqi, good_rate,
                   RANK() OVER (PARTITION BY stat_year ORDER BY avg_aqi ASC) AS ranking
            FROM dws_city_yearly
        """)
        logger.info(f"  城市排名: {cursor.rowcount} 条")

        # ===== 2. 污染特征分析 =====
        cursor.execute("DELETE FROM ads_pollution_analysis")
        cursor.execute("""
            INSERT INTO ads_pollution_analysis
            (stat_year, city_name, pm25_exceed_days, pm10_exceed_days,
             o3_exceed_days, no2_exceed_days, primary_pollutant)
            SELECT
                YEAR(record_date), city_name,
                SUM(CASE WHEN pm25 > 75 THEN 1 ELSE 0 END),
                SUM(CASE WHEN pm10 > 150 THEN 1 ELSE 0 END),
                SUM(CASE WHEN o3 > 160 THEN 1 ELSE 0 END),
                SUM(CASE WHEN no2 > 100 THEN 1 ELSE 0 END),
                CASE
                    WHEN SUM(CASE WHEN pm25 > 75 THEN 1 ELSE 0 END) >=
                         GREATEST(SUM(CASE WHEN pm10 > 150 THEN 1 ELSE 0 END),
                                  SUM(CASE WHEN o3 > 160 THEN 1 ELSE 0 END),
                                  SUM(CASE WHEN no2 > 100 THEN 1 ELSE 0 END))
                    THEN 'PM2.5'
                    WHEN SUM(CASE WHEN pm10 > 150 THEN 1 ELSE 0 END) >=
                         GREATEST(SUM(CASE WHEN o3 > 160 THEN 1 ELSE 0 END),
                                  SUM(CASE WHEN no2 > 100 THEN 1 ELSE 0 END))
                    THEN 'PM10'
                    WHEN SUM(CASE WHEN o3 > 160 THEN 1 ELSE 0 END) >=
                         SUM(CASE WHEN no2 > 100 THEN 1 ELSE 0 END)
                    THEN 'O3'
                    ELSE 'NO2'
                END
            FROM dwd_air_quality WHERE is_valid = 1
            GROUP BY YEAR(record_date), city_name
        """)
        logger.info(f"  污染特征: {cursor.rowcount} 条")

        # ===== 3. 同比环比趋势 =====
        cursor.execute("DELETE FROM ads_trend_analysis")
        cursor.execute("""
            INSERT INTO ads_trend_analysis
            (stat_year, stat_month, city_name, current_aqi, prev_period_aqi,
             yoy_change, mom_change, trend)
            SELECT
                m.stat_year, m.stat_month, m.city_name, m.avg_aqi,
                LAG(m.avg_aqi) OVER (PARTITION BY m.city_name ORDER BY m.stat_year, m.stat_month),
                ROUND((m.avg_aqi - LAG(m.avg_aqi, 12)
                    OVER (PARTITION BY m.city_name ORDER BY m.stat_year, m.stat_month))
                    * 100.0 / NULLIF(LAG(m.avg_aqi, 12)
                    OVER (PARTITION BY m.city_name ORDER BY m.stat_year, m.stat_month), 0), 2),
                ROUND((m.avg_aqi - LAG(m.avg_aqi)
                    OVER (PARTITION BY m.city_name ORDER BY m.stat_year, m.stat_month))
                    * 100.0 / NULLIF(LAG(m.avg_aqi)
                    OVER (PARTITION BY m.city_name ORDER BY m.stat_year, m.stat_month), 0), 2),
                CASE
                    WHEN m.avg_aqi < LAG(m.avg_aqi)
                        OVER (PARTITION BY m.city_name ORDER BY m.stat_year, m.stat_month) * 0.95
                    THEN '改善'
                    WHEN m.avg_aqi > LAG(m.avg_aqi)
                        OVER (PARTITION BY m.city_name ORDER BY m.stat_year, m.stat_month) * 1.05
                    THEN '恶化'
                    ELSE '持平'
                END
            FROM dws_city_monthly m
        """)
        logger.info(f"  趋势分析: {cursor.rowcount} 条")

        conn.commit()
        end_time = datetime.now()
        write_etl_log('ads_builder', 'ads_*', 'SUCCESS',
                      0, 0, 0, start_time, end_time)
        logger.info("ADS层完成")

    except Exception as e:
        conn.rollback()
        logger.error(f"ADS失败: {e}")
        write_etl_log('ads_builder', 'ads_*', 'FAILED',
                      0, 0, 0, start_time, datetime.now(), str(e))
    finally:
        conn.close()

if __name__ == '__main__':
    run_ads_etl()
