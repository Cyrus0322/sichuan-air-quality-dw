# 📊 项目运行结果展示

## 1. 数据库表结构（DBeaver）

这里展示 ETL 建表完成后，MySQL 数据库中创建的所有 10 张数仓表（详细语句在sql文件夹里）：


<img width="1083" height="695" alt="image" src="https://github.com/user-attachments/assets/70e3c5d9-23e3-4f5e-89cd-cac7142eba48" />


## 2. 爬虫效果

爬虫成功执行：

<img width="2346" height="1221" alt="Snipaste_2026-07-18_13-09-14" src="https://github.com/user-attachments/assets/2378e32d-74a4-4155-9037-da64660a5255" />


## 3. ETL 调度执行日志

通过任务调度器 (`scheduler.py`) 跑出的流水线日志：

<img width="1450" height="1695" alt="Snipaste_2026-07-18_13-58-41" src="https://github.com/user-attachments/assets/170160b0-ef5e-46ab-a812-4f4afd9d9d3e" />

## 4.在 DBeaver 里验证数据

-- 2024年四川省城市排名（谁空气最好？）

SELECT ranking, city_name, avg_aqi, good_rate

FROM ads_city_ranking

WHERE stat_year = 2024

ORDER BY ranking;

<img width="1292" height="1069" alt="image" src="https://github.com/user-attachments/assets/6c611ca0-4faa-49b6-a3fc-ee2f6ba1bdad" />

-- 成都2024年各月趋势

SELECT stat_month, current_aqi, mom_change, trend

FROM ads_trend_analysis

WHERE city_name = '成都' AND stat_year = 2024

ORDER BY stat_month;

<img width="1291" height="774" alt="image" src="https://github.com/user-attachments/assets/659b97cf-f83b-49d6-b537-7b4cbc43ead2" />

-- 各区域空气对比

SELECT d.region, ROUND(AVG(y.avg_aqi), 1) AS 区域年均AQI

FROM dws_city_yearly y

JOIN dim_city d ON y.city_name = d.city_name

WHERE y.stat_year = 2024

GROUP BY d.region

ORDER BY 区域年均AQI;

<img width="845" height="449" alt="image" src="https://github.com/user-attachments/assets/bb631c11-5e44-4966-9639-71310fe266c2" />

-- ETL日志

SELECT * FROM etl_log ORDER BY created_at DESC LIMIT 10;

<img width="2382" height="381" alt="image" src="https://github.com/user-attachments/assets/76092ca0-976a-493a-95b8-a8eaa4c63614" />
