
"""
调度器：按顺序执行 ODS → DWD → DWS → ADS 全链路
用法:
    python scheduler.py              # 一次性全量执行
    python scheduler.py --schedule    # 定时调度模式（每天02:00）
"""
import sys
import pymysql
from datetime import datetime
from config import DB_CONFIG
from etl_logger import setup_logger, write_etl_log

logger = setup_logger('scheduler')

def run_full_pipeline():
    pipeline_start = datetime.now()
    logger.info("=" * 50)
    logger.info("四川省空气质量数据仓库 ETL 流水线启动")
    logger.info("=" * 50)

    steps = [
        ('ODS层入库', 'ods_loader', 'ods_air_quality'),
        ('DWD层清洗', 'dwd_cleaner', 'dwd_air_quality'),
        ('DWS层汇总', 'dws_aggregator', 'dws_*'),
        ('ADS层指标', 'ads_builder', 'ads_*'),
    ]

    for step_name, module_name, table_name in steps:
        logger.info(f"\n>>> {step_name}")
        step_start = datetime.now()
        try:
            if module_name == 'ods_loader':
                import ods_loader; ods_loader.load_csv_to_ods()
            elif module_name == 'dwd_cleaner':
                import dwd_cleaner; dwd_cleaner.run_dwd_etl()
            elif module_name == 'dws_aggregator':
                import dws_aggregator; dws_aggregator.run_dws_etl()
            elif module_name == 'ads_builder':
                import ads_builder; ads_builder.run_ads_etl()
            logger.info(f"<<< {step_name} ✓")
        except Exception as e:
            logger.error(f"<<< {step_name} ✗ : {e}")
            write_etl_log('scheduler', table_name, 'FAILED',
                          remark=str(e), start_time=step_start,
                          end_time=datetime.now())
            logger.error("流水线中止")
            return False

    print_summary()
    elapsed = (datetime.now() - pipeline_start).total_seconds()
    logger.info(f"\n流水线完成, 耗时 {elapsed:.1f} 秒")
    return True

def print_summary():
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    logger.info("\n" + "=" * 50)
    logger.info("数据仓库概览")
    logger.info("=" * 50)

    tables = [
        ('ods_air_quality',      'ODS-原始数据'),
        ('dwd_air_quality',      'DWD-清洗明细'),
        ('dws_city_monthly',     'DWS-月度汇总'),
        ('dws_city_quarterly',   'DWS-季度汇总'),
        ('dws_city_yearly',      'DWS-年度汇总'),
        ('ads_city_ranking',     'ADS-城市排名'),
        ('ads_pollution_analysis','ADS-污染分析'),
        ('ads_trend_analysis',   'ADS-趋势分析'),
    ]
    for table, desc in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        logger.info(f"  {desc}: {cursor.fetchone()[0]:>8} 条")

    cursor.execute("""
        SELECT task_name, status, start_time, end_time
        FROM etl_log ORDER BY created_at DESC LIMIT 4
    """)
    logger.info("\n最近ETL:")
    for task, status, start, end in cursor.fetchall():
        logger.info(f"  {task}: {status} ({start} → {end})")

    conn.close()

def run_scheduled():
    import schedule, time
    logger.info("调度器启动: 每天 02:00 执行")
    schedule.every().day.at("02:00").do(run_full_pipeline)
    run_full_pipeline()
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == '__main__':
    if '--schedule' in sys.argv:
        run_scheduled()
    else:
        run_full_pipeline()
