# 四川城市空气质量历史数据爬虫

## 数据来源
[天气后报](https://www.tianqihoubao.com/aqi/) - 中国环境监测总站数据

## 覆盖范围
- **城市**：四川省全部21个市州
- **时间**：2015年1月 ~ 2025年12月
- **指标**：AQI指数、质量等级、排名、PM2.5、PM10、NO2、SO2、CO、O3

## 支持的城市

| 城市 | 网站slug | 备注 |
|------|----------|------|
| 成都 | chengdu | |
| 自贡 | zigong | |
| 攀枝花 | panzhihua | |
| 泸州 | luzhou | |
| 德阳 | deyang | |
| 绵阳 | mianyang | |
| 广元 | guangyuan | |
| 遂宁 | scsuining | 注意：不是suining（那是江苏睢宁）|
| 内江 | neijiang | |
| 乐山 | leshan | |
| 南充 | nanchong | |
| 眉山 | meishan | |
| 宜宾 | yibin | |
| 广安 | guangan | |
| 达州 | dazhou | |
| 雅安 | yaan | |
| 巴中 | bazhong | 网站列顺序与其他城市不同，爬虫已兼容 |
| 资阳 | ziyang | |
| 阿坝 | aba | |
| 甘孜 | ganzi | |
| 凉山 | liangshan | |

## 安装

```bash
# 1. 安装依赖
pip install -r requirements.txt
```

## 使用方法

```bash
# 爬取所有城市所有年份（耗时较长，建议分段）
python crawler.py

# 爬取单个城市所有年份
python crawler.py --city 德阳

# 爬取所有城市某一年
python crawler.py --year 2024

# 爬取单个城市某一年
python crawler.py --city 成都 --year 2025

# 强制重新爬取（忽略已有数据）
python crawler.py --force

# 自定义年份范围
python crawler.py --start-year 2020 --end-year 2024
```

## 输出
数据保存为 `data/sichuan_air_quality_all.csv`，字段包括：
日期、城市、AQI指数、质量等级、当天AQI排名、PM2.5、PM10、NO2、SO2、CO、O3

## 注意事项
1. 爬虫内置了请求间隔（1.5~3.5秒），请勿修改为更短，否则可能被封IP
2. 支持断点续爬：如果中途停止，再次运行会跳过已爬取的数据
3. 数据仅供参考，来源标注为中国环境监测总站
