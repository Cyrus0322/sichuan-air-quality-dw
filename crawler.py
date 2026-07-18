#!/usr/bin/env python3
"""
四川城市空气质量历史数据爬虫
数据来源：天气后报 tianqihoubao.com/aqi/
支持四川省21个市州，2015-2025年月度AQI数据

用法:
    python crawler.py                        # 爬取所有城市所有年份
    python crawler.py --city 德阳            # 爬取单个城市
    python crawler.py --year 2024            # 爬取所有城市指定年份
    python crawler.py --city 成都 --year 2025  # 爬取单个城市指定年份
    python crawler.py --force                # 强制重新爬取（忽略已有数据检查）
"""

import os
import csv
import time
import random
import logging
import argparse
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests
import urllib3
from bs4 import BeautifulSoup

# 禁用 SSL 证书验证警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==============================================================================
# 配置
# ==============================================================================

# 四川省21个市州 → 网站slug映射
CITY_SLUG_MAP: Dict[str, str] = {
    '成都':     'chengdu',
    '自贡':     'zigong',
    '攀枝花':   'panzhihua',
    '泸州':     'luzhou',
    '德阳':     'deyang',
    '绵阳':     'mianyang',
    '广元':     'guangyuan',
    '遂宁':     'scsuining',   # 注意：suining 是江苏睢宁，四川遂宁需用 scsuining
    '内江':     'neijiang',
    '乐山':     'leshan',
    '南充':     'nanchong',
    '眉山':     'meishan',
    '宜宾':     'yibin',
    '广安':     'guangan',
    '达州':     'dazhou',
    '雅安':     'yaan',
    '巴中':     'bazhong',
    '资阳':     'ziyang',
    '阿坝':     'aba',
    '甘孜':     'ganzi',
    '凉山':     'liangshan',
}

# 数据年份范围
YEAR_START = 2015
YEAR_END = 2025  # 包含此年

BASE_URL = 'https://www.tianqihoubao.com/aqi/{slug}-{yearmonth}.html'
DATA_DIR = Path(__file__).parent / 'data'
CSV_FILE = DATA_DIR / 'sichuan_air_quality_all.csv'

# 请求头 —— 伪装浏览器
HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/126.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive',
}

# 请求间隔（秒）—— 太快会被封
DELAY_MIN = 1.5
DELAY_MAX = 3.5

# 失败重试
MAX_RETRIES = 3
RETRY_DELAY = 5  # 秒

# 超时
REQUEST_TIMEOUT = 20

# 日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
logger = logging.getLogger(__name__)


# ==============================================================================
# 工具函数
# ==============================================================================

def random_delay() -> None:
    """随机延迟，避免被封IP"""
    delay = random.uniform(DELAY_MIN, DELAY_MAX)
    time.sleep(delay)


def build_url(slug: str, year: int, month: int) -> str:
    """构建目标URL"""
    yearmonth = f'{year}{month:02d}'
    return BASE_URL.format(slug=slug, yearmonth=yearmonth)


# ==============================================================================
# HTML解析
# ==============================================================================

def parse_table(html: str, city_name: str) -> List[Dict]:
    """
    从HTML中解析AQI数据表格。
    
    网站有两种列顺序：
    - 标准（大多数城市）：日期 | AQI指数 | 质量等级 | 排名 | PM2.5 | PM10 | No2 | So2 | Co | O3
    - 巴中特殊：         日期 | 质量等级 | AQI指数 | 排名 | PM2.5 | PM10 | So2 | No2 | Co | O3
    
    本函数通过读取表头动态识别列位置，兼容两种格式。
    """
    soup = BeautifulSoup(html, 'html.parser')

    # 找到数据表格 —— 页面中第一个包含AQI数据的table
    table = soup.find('table')
    if not table:
        logger.warning(f'[{city_name}] 页面中未找到表格')
        return []

    rows = table.find_all('tr')
    if len(rows) < 2:
        logger.warning(f'[{city_name}] 表格行数不足')
        return []

    # ---- 解析表头，确定列索引 ----
    header_cells = rows[0].find_all('th')
    if not header_cells:
        # 有些情况下表头用td而非th
        header_cells = rows[0].find_all('td')
    
    header_texts = [cell.get_text(strip=True) for cell in header_cells]
    
    # 建立列名→索引的映射
    col_idx = {}
    for i, text in enumerate(header_texts):
        col_idx[text] = i

    # 验证必须的列是否存在
    required = ['日期', 'AQI指数', '质量等级']
    for col in required:
        if col not in col_idx:
            logger.warning(f'[{city_name}] 表头缺少列: {col}，实际表头: {header_texts}')
            return []

    def get_cell(row_cells, col_name, default=''):
        """安全地从行中获取指定列的文本"""
        idx = col_idx.get(col_name)
        if idx is None or idx >= len(row_cells):
            return default
        return row_cells[idx].get_text(strip=True)

    # ---- 解析数据行 ----
    records = []
    for row in rows[1:]:
        cells = row.find_all('td')
        if len(cells) < 4:
            continue  # 跳过空行或格式不符的行

        date_str = get_cell(cells, '日期')
        if not date_str or not re.match(r'\d{4}-\d{2}-\d{2}', date_str):
            continue  # 跳过非数据行

        aqi_str = get_cell(cells, 'AQI指数')
        level = get_cell(cells, '质量等级')
        ranking_str = get_cell(cells, '当天AQI排名')
        pm25_str = get_cell(cells, 'PM2.5')
        pm10_str = get_cell(cells, 'PM10')
        no2_str = get_cell(cells, 'No2')
        so2_str = get_cell(cells, 'So2')
        co_str = get_cell(cells, 'Co')
        o3_str = get_cell(cells, 'O3')

        # 转换数值
        def safe_int(s):
            try:
                return int(s)
            except (ValueError, TypeError):
                return None

        def safe_float(s):
            try:
                return float(s)
            except (ValueError, TypeError):
                return None

        record = {
            'date':        date_str,
            'city':        city_name,
            'aqi':         safe_int(aqi_str),
            'level':       level,
            'ranking':     safe_int(ranking_str),
            'pm25':        safe_int(pm25_str),
            'pm10':        safe_int(pm10_str),
            'no2':         safe_int(no2_str),
            'so2':         safe_int(so2_str),
            'co':          safe_float(co_str),
            'o3':          safe_int(o3_str),
        }

        # 基本校验：AQI必须为有效数字
        if record['aqi'] is not None:
            records.append(record)

    return records


# ==============================================================================
# 网络请求
# ==============================================================================

def fetch_month_data(city_name: str, slug: str, year: int, month: int,
                     session: requests.Session) -> Optional[List[Dict]]:
    """
    获取某城市某月的AQI数据。
    返回数据列表，如果页面无数据则返回空列表，如果请求失败返回None。
    """
    url = build_url(slug, year, month)
    
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT, verify=False)

            if resp.status_code == 404:
                logger.info(f'[{city_name}] {year}年{month}月 页面无数据(404)')
                return []

            resp.raise_for_status()

            # 尝试自动检测编码
            resp.encoding = resp.apparent_encoding or 'utf-8'

            records = parse_table(resp.text, city_name)

            if records:
                logger.info(
                    f'[{city_name}] {year}年{month}月 ✓ {len(records)}条 '
                    f'(AQI: {records[0]["aqi"]}~{records[-1]["aqi"]})'
                )
            else:
                logger.info(f'[{city_name}] {year}年{month}月 - 表格为空')

            return records

        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else '?'
            logger.warning(f'[{city_name}] {year}-{month:02d} HTTP错误 {status} (尝试 {attempt}/{MAX_RETRIES})')
            if status == 404:
                return []  # 404不重试
        except requests.exceptions.RequestException as e:
            logger.warning(f'[{city_name}] {year}-{month:02d} 请求异常: {e} (尝试 {attempt}/{MAX_RETRIES})')

        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY * attempt)

    logger.error(f'[{city_name}] {year}-{month:02d} ✗ 全部重试失败')
    return None  # None 表示失败


# ==============================================================================
# CSV读写
# ==============================================================================

CSV_COLUMNS = [
    'date', 'city', 'aqi', 'level', 'ranking',
    'pm25', 'pm10', 'no2', 'so2', 'co', 'o3',
]

CSV_HEADER_CN = [
    '日期', '城市', 'AQI指数', '质量等级', '当天AQI排名',
    'PM2.5', 'PM10', 'NO2', 'SO2', 'CO', 'O3',
]


def ensure_csv_exists():
    """确保CSV文件存在且有表头"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not CSV_FILE.exists():
        with open(CSV_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADER_CN)
        logger.info(f'创建CSV文件: {CSV_FILE}')


def load_existing_records() -> List[Dict]:
    """读取已有的CSV数据"""
    if not CSV_FILE.exists():
        return []
    records = []
    with open(CSV_FILE, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
    return records


def build_existing_set(records: List[Dict]) -> set:
    """构建 (日期, 城市) 集合，用于快速查重"""
    return {(r['date'], r['city']) for r in records}


def append_records(new_records: List[Dict]):
    """追加记录到CSV文件"""
    if not new_records:
        return
    with open(CSV_FILE, 'a', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        for r in new_records:
            writer.writerow([
                r['date'], r['city'], r['aqi'], r['level'], r['ranking'],
                r['pm25'], r['pm10'], r['no2'], r['so2'], r['co'], r['o3'],
            ])


# ==============================================================================
# 主爬虫类
# ==============================================================================

class AirQualityCrawler:
    def __init__(self, force: bool = False):
        self.session = requests.Session()
        self.force = force
        self.existing_keys: set = set()
        self.stats = {
            'success': 0,
            'empty': 0,
            'failed': 0,
            'skipped': 0,
            'total_records': 0,
        }

    def _check_existing(self) -> None:
        """加载已有数据，用于跳过已爬取的月份"""
        if self.force:
            logger.info('强制模式：不检查已有数据')
            # 强制模式下重建CSV
            ensure_csv_exists()
            return

        records = load_existing_records()
        self.existing_keys = build_existing_set(records)
        logger.info(f'已加载 {len(records)} 条已有记录')

    def _has_month(self, city: str, year: int, month: int) -> bool:
        """检查某月数据是否已存在"""
        if self.force:
            return False
        # 检查该月任意一天是否存在
        prefix = f'{year}-{month:02d}-'
        return any(
            key[0].startswith(prefix) and key[1] == city
            for key in self.existing_keys
        )

    def crawl_city(self, city: str, slug: str,
                   years: range) -> None:
        """爬取一个城市的所有年份数据"""
        logger.info(f'\n{"=" * 50}')
        logger.info(f'开始爬取: {city} ({slug})')
        logger.info(f'{"=" * 50}')

        # 构建任务列表
        tasks = []
        for year in years:
            for month in range(1, 13):
                tasks.append((year, month))

        for i, (year, month) in enumerate(tasks):
            # 检查已有数据
            if self._has_month(city, year, month):
                logger.debug(f'[{city}] {year}年{month}月 已存在，跳过')
                self.stats['skipped'] += 1
                continue

            logger.info(
                f'[{city}] ({i+1}/{len(tasks)}) '
                f'{year}年{month}月 ...'
            )

            result = fetch_month_data(city, slug, year, month, self.session)

            if result is None:
                # 请求失败
                self.stats['failed'] += 1
            elif len(result) == 0:
                # 无数据
                self.stats['empty'] += 1
            else:
                # 成功
                append_records(result)
                self.stats['success'] += 1
                self.stats['total_records'] += len(result)
                # 更新已有记录集合
                for r in result:
                    self.existing_keys.add((r['date'], r['city']))

            random_delay()

    def crawl(self, cities: Optional[Dict[str, str]] = None,
              year_start: int = YEAR_START,
              year_end: int = YEAR_END) -> None:
        """
        主爬取流程
        
        Args:
            cities: 城市映射字典，默认爬取全部21城
            year_start: 起始年份
            year_end: 结束年份（包含）
        """
        if cities is None:
            cities = CITY_SLUG_MAP

        ensure_csv_exists()
        self._check_existing()

        years = range(year_start, year_end + 1)
        total_cities = len(cities)

        logger.info(f'爬取计划: {total_cities}个城市, {year_start}-{year_end}年')
        logger.info(f'数据输出: {CSV_FILE}')
        if self.force:
            logger.info('⚠️  强制模式：将重新爬取所有数据')
        logger.info('')

        start_time = time.time()

        for idx, (city, slug) in enumerate(cities.items(), 1):
            logger.info(f'\n>>> 进度: {idx}/{total_cities} 个城市')
            self.crawl_city(city, slug, years)

        elapsed = time.time() - start_time
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)

        logger.info(f'\n{"=" * 50}')
        logger.info(f'爬取完成！耗时: {minutes}分{seconds}秒')
        logger.info(f'  成功: {self.stats["success"]}个月')
        logger.info(f'  无数据: {self.stats["empty"]}个月')
        logger.info(f'  失败: {self.stats["failed"]}个月')
        logger.info(f'  跳过(已存在): {self.stats["skipped"]}个月')
        logger.info(f'  新增记录: {self.stats["total_records"]}条')
        logger.info(f'  数据文件: {CSV_FILE}')
        logger.info(f'{"=" * 50}')


# ==============================================================================
# 入口
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='四川城市空气质量历史数据爬虫 (天气后报)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python crawler.py                            # 爬取全部
  python crawler.py --city 德阳                # 只爬德阳
  python crawler.py --city 成都 --year 2024    # 成都2024年
  python crawler.py --year 2025                # 所有城市2025年
  python crawler.py --force                    # 强制重爬全部
        """
    )
    parser.add_argument('--city', type=str, default=None,
                        help='指定城市名称（如：德阳），不指定则爬所有21个城市')
    parser.add_argument('--year', type=int, default=None,
                        help='指定年份（如：2024），不指定则爬所有年份')
    parser.add_argument('--force', action='store_true',
                        help='强制重新爬取（忽略已有数据）')
    parser.add_argument('--start-year', type=int, default=YEAR_START,
                        help=f'起始年份（默认{YEAR_START}）')
    parser.add_argument('--end-year', type=int, default=YEAR_END,
                        help=f'结束年份（默认{YEAR_END}）')

    args = parser.parse_args()

    # 确定年份范围
    if args.year is not None:
        year_start = year_end = args.year
    else:
        year_start = args.start_year
        year_end = args.end_year

    # 确定城市列表
    if args.city:
        if args.city not in CITY_SLUG_MAP:
            logger.error(f'未知城市: {args.city}')
            logger.info(f'可用城市: {", ".join(sorted(CITY_SLUG_MAP.keys()))}')
            return
        cities = {args.city: CITY_SLUG_MAP[args.city]}
    else:
        cities = None  # 全部

    crawler = AirQualityCrawler(force=args.force)
    crawler.crawl(cities=cities, year_start=year_start, year_end=year_end)


if __name__ == '__main__':
    main()
