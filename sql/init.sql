-- ============================================
-- 创建数据库
-- ============================================
CREATE DATABASE IF NOT EXISTS air_quality_dw
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE air_quality_dw;

-- ============================================
-- ODS层：原始数据（保持爬虫输出的原始格式，加元数据）
-- ============================================
CREATE TABLE ods_air_quality (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    record_date DATE NOT NULL COMMENT '数据日期',
    city_name VARCHAR(20) NOT NULL COMMENT '城市名称',
    aqi INT COMMENT 'AQI指数',
    quality_level VARCHAR(10) COMMENT '质量等级(优/良/轻度污染/中度污染/重度污染/严重污染)',
    aqi_ranking INT COMMENT '当天AQI排名',
    pm25 DECIMAL(10,2) COMMENT 'PM2.5浓度(μg/m³)',
    pm10 DECIMAL(10,2) COMMENT 'PM10浓度(μg/m³)',
    no2 DECIMAL(10,2) COMMENT 'NO2浓度(μg/m³)',
    so2 DECIMAL(10,2) COMMENT 'SO2浓度(μg/m³)',
    co DECIMAL(10,2) COMMENT 'CO浓度(mg/m³)',
    o3 DECIMAL(10,2) COMMENT 'O3浓度(μg/m³)',
    -- 元数据字段
    load_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '数据加载时间',
    data_source VARCHAR(50) DEFAULT 'tianqihoubao.com' COMMENT '数据来源',
    UNIQUE KEY uk_date_city (record_date, city_name)
) COMMENT = 'ODS层-四川省空气质量原始数据';

-- ============================================
-- DWD层：清洗后的明细数据
-- ============================================
CREATE TABLE dwd_air_quality (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    record_date DATE NOT NULL COMMENT '数据日期',
    city_name VARCHAR(20) NOT NULL COMMENT '城市名称',
    aqi INT COMMENT 'AQI指数',
    aqi_level VARCHAR(10) COMMENT '空气质量等级',
    quality_level VARCHAR(10) COMMENT '质量等级(原始值)',
    aqi_ranking INT COMMENT '当天AQI排名',
    pm25 DECIMAL(10,2) COMMENT 'PM2.5浓度(μg/m³)',
    pm10 DECIMAL(10,2) COMMENT 'PM10浓度(μg/m³)',
    so2 DECIMAL(10,2) COMMENT 'SO2浓度(μg/m³)',
    no2 DECIMAL(10,2) COMMENT 'NO2浓度(μg/m³)',
    co DECIMAL(10,2) COMMENT 'CO浓度(mg/m³)',
    o3 DECIMAL(10,2) COMMENT 'O3浓度(μg/m³)',
    is_valid TINYINT DEFAULT 1 COMMENT '是否有效(1有效/0异常)',
    data_quality_remark VARCHAR(200) COMMENT '数据质量备注',
    etl_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT 'ETL处理时间',
    UNIQUE KEY uk_date_city (record_date, city_name),
    INDEX idx_city_date (city_name, record_date),
    INDEX idx_year_city ((YEAR(record_date)), city_name)
) COMMENT = 'DWD层-清洗后空气质量明细数据';

-- ============================================
-- DWS层：汇总数据
-- ============================================

-- 月度汇总
CREATE TABLE dws_city_monthly (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_year INT NOT NULL COMMENT '年份',
    stat_month INT NOT NULL COMMENT '月份',
    city_name VARCHAR(20) NOT NULL COMMENT '城市',
    avg_aqi DECIMAL(6,2) COMMENT '月均AQI',
    max_aqi INT COMMENT '月最高AQI',
    min_aqi INT COMMENT '月最低AQI',
    avg_pm25 DECIMAL(8,2) COMMENT '月均PM2.5',
    avg_pm10 DECIMAL(8,2) COMMENT '月均PM10',
    avg_so2 DECIMAL(8,2) COMMENT '月均SO2',
    avg_no2 DECIMAL(8,2) COMMENT '月均NO2',
    avg_co DECIMAL(8,2) COMMENT '月均CO',
    avg_o3 DECIMAL(8,2) COMMENT '月均O3',
    total_days INT COMMENT '总天数',
    good_days INT COMMENT '优良天数(AQI<=100)',
    pollution_days INT COMMENT '污染天数(AQI>100)',
    good_rate DECIMAL(5,2) COMMENT '优良率(%)',
    etl_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_month_city (stat_year, stat_month, city_name)
) COMMENT = 'DWS层-城市月度汇总';

-- 季度汇总
CREATE TABLE dws_city_quarterly (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_year INT NOT NULL COMMENT '年份',
    stat_quarter INT NOT NULL COMMENT '季度(1-4)',
    city_name VARCHAR(20) NOT NULL COMMENT '城市',
    avg_aqi DECIMAL(6,2) COMMENT '季均AQI',
    avg_pm25 DECIMAL(8,2) COMMENT '季均PM2.5',
    avg_pm10 DECIMAL(8,2) COMMENT '季均PM10',
    total_days INT COMMENT '总天数',
    good_days INT COMMENT '优良天数',
    good_rate DECIMAL(5,2) COMMENT '优良率(%)',
    etl_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_quarter_city (stat_year, stat_quarter, city_name)
) COMMENT = 'DWS层-城市季度汇总';

-- 年度汇总
CREATE TABLE dws_city_yearly (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_year INT NOT NULL COMMENT '年份',
    city_name VARCHAR(20) NOT NULL COMMENT '城市',
    avg_aqi DECIMAL(6,2) COMMENT '年均AQI',
    max_aqi INT COMMENT '年最高AQI',
    min_aqi INT COMMENT '年最低AQI',
    avg_pm25 DECIMAL(8,2) COMMENT '年均PM2.5',
    avg_pm10 DECIMAL(8,2) COMMENT '年均PM10',
    total_days INT COMMENT '总天数',
    good_days INT COMMENT '优良天数',
    pollution_days INT COMMENT '污染天数',
    good_rate DECIMAL(5,2) COMMENT '优良率(%)',
    heavy_pollution_days INT COMMENT '重度及以上污染天数',
    etl_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_year_city (stat_year, city_name)
) COMMENT = 'DWS层-城市年度汇总';

-- ============================================
-- ADS层：业务应用指标
-- ============================================

-- 城市空气质量排名
CREATE TABLE ads_city_ranking (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_year INT NOT NULL COMMENT '年份',
    city_name VARCHAR(20) NOT NULL COMMENT '城市',
    avg_aqi DECIMAL(6,2) COMMENT '年均AQI',
    good_rate DECIMAL(5,2) COMMENT '优良率(%)',
    ranking INT COMMENT 'AQI排名(1=最好)',
    etl_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_year_city (stat_year, city_name)
) COMMENT = 'ADS层-四川省城市空气质量年度排名';

-- 污染特征分析
CREATE TABLE ads_pollution_analysis (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_year INT NOT NULL COMMENT '年份',
    city_name VARCHAR(20) NOT NULL COMMENT '城市',
    pm25_exceed_days INT COMMENT 'PM2.5超标天数(>75μg/m³)',
    pm10_exceed_days INT COMMENT 'PM10超标天数(>150μg/m³)',
    o3_exceed_days INT COMMENT 'O3超标天数(>160μg/m³)',
    no2_exceed_days INT COMMENT 'NO2超标天数(>100μg/m³)',
    primary_pollutant VARCHAR(20) COMMENT '首要污染物',
    etl_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_year_city (stat_year, city_name)
) COMMENT = 'ADS层-污染特征分析';

-- 同比环比趋势
CREATE TABLE ads_trend_analysis (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_year INT NOT NULL COMMENT '年份',
    stat_month INT COMMENT '月份(NULL=年度)',
    city_name VARCHAR(20) NOT NULL COMMENT '城市',
    current_aqi DECIMAL(6,2) COMMENT '当期AQI',
    prev_period_aqi DECIMAL(6,2) COMMENT '上期AQI',
    yoy_change DECIMAL(6,2) COMMENT '同比变化(%)',
    mom_change DECIMAL(6,2) COMMENT '环比变化(%)',
    trend VARCHAR(10) COMMENT '趋势(改善/恶化/持平)',
    etl_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_period_city (stat_year, stat_month, city_name)
) COMMENT = 'ADS层-同比环比趋势分析';

-- ============================================
-- 辅助表：城市维度 + ETL日志
-- ============================================

CREATE TABLE dim_city (
    city_id INT AUTO_INCREMENT PRIMARY KEY,
    city_name VARCHAR(20) NOT NULL,
    province VARCHAR(20) DEFAULT '四川',
    region VARCHAR(20) COMMENT '所属区域(成都平原/川南/川东北/川西高原)'
) COMMENT = '维度表-城市信息';

CREATE TABLE etl_log (
    log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    task_name VARCHAR(50) NOT NULL COMMENT '任务名称',
    target_table VARCHAR(50) NOT NULL COMMENT '目标表',
    status VARCHAR(10) NOT NULL COMMENT 'SUCCESS/FAILED',
    source_rows INT COMMENT '源数据行数',
    target_rows INT COMMENT '写入行数',
    error_rows INT DEFAULT 0 COMMENT '异常行数',
    start_time DATETIME COMMENT '开始时间',
    end_time DATETIME COMMENT '结束时间',
    remark TEXT COMMENT '备注',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) COMMENT = 'ETL执行日志表';

-- 插入四川省21个市州维度数据
INSERT INTO dim_city (city_name, province, region) VALUES
('成都', '四川', '成都平原'), ('德阳', '四川', '成都平原'),
('绵阳', '四川', '成都平原'), ('眉山', '四川', '成都平原'),
('资阳', '四川', '成都平原'), ('遂宁', '四川', '成都平原'),
('乐山', '四川', '成都平原'), ('雅安', '四川', '成都平原'),
('南充', '四川', '川东北'), ('广安', '四川', '川东北'),
('达州', '四川', '川东北'), ('巴中', '四川', '川东北'),
('广元', '四川', '川东北'), ('自贡', '四川', '川南'),
('泸州', '四川', '川南'), ('内江', '四川', '川南'),
('宜宾', '四川', '川南'), ('攀枝花', '四川', '川西高原'),
('凉山', '四川', '川西高原'), ('阿坝', '四川', '川西高原'),
('甘孜', '四川', '川西高原');