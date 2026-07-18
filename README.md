# 🌍 四川省空气质量数据仓库 (2015-2025)

> 基于四川省 21 个市州 10 年跨度空气质量数据的离线数据仓库实战项目。

## 📖 项目简介
本项目通过爬虫采集四川省21个市州2015~2025年的空气质量数据，设计并落地了一个完整的离线数仓。
采用 **ODS → DWD → DWS → ADS** 经典四层架构，配合 ETL 流水线和自动化调度系统，模拟了真实企业的数据开发流程。

## 🛠️ 技术栈
| 技术 | 用途 |
| :--- | :--- |
| **Python 3.12** | 核心开发语言 (爬虫 + ETL 脚本) |
| **BeautifulSoup4** | 静态网页数据解析与采集 |
| **MySQL 9.7** | 数仓数据存储引擎 |
| **Pandas** | 数据分析与清洗辅助 |
| **Schedule** | Python 任务调度器 |

## 🏗️ 数仓架构

| 层级 | 核心操作 | 作用 |
| :--- | :--- | :--- |
| **ODS层** | 数据采集 (Crawler) | 保留爬虫原始数据格式 (ods_air_quality) |
| **↓** | 清洗去重、异常标记 | 质量审计和清洗 |
| **DWD层** | 明细数据 | 标准化的基础事实表 (dwd_air_quality) |
| **↓** | SQL GROUP BY + 聚合 | 按时间、城市维度汇总 |
| **DWS层** | 月/季/年汇总 | 高度聚合的宽表 |
| **↓** | 窗口函数 (RANK/LAG) | 计算排名和同比/环比 |
| **ADS层** | 排名/污染/趋势 | 面向业务应用的数据集市 |

## 📊 数据规模
- 📍 **地理覆盖**：四川省 21 个市州
- 📅 **时间跨度**：2015年1月 ~ 2025年12月
- 📈 **数据指标**：AQI指数、质量等级、AQI排名、PM2.5、PM10、NO2、SO2、CO、O3
- 📦 **数据总量**：约 **70,000+** 条历史记录

## 🚀 快速开始

### 1. 环境准备与依赖安装
克隆代码后，首先安装 Python 依赖库：
```bash
pip install -r requirements.txt
```

### 2. 数据库配置 (核心)
> ⚠️ **安全提醒**：请不要将真实的数据库密码提交到 GitHub！
修改项目中的 `config.py` 文件，填入你自己的 MySQL 连接信息：
```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '你的数据库密码', 
    'database': 'air_quality_dw',
}
```
*(建议：可以保留一个 `config.example.py` 模板，真实的 `config.py` 忽略在 `.gitignore` 中)*

### 3. 初始化数据表
打开 DBeaver 连接你的 MySQL，执行 `sql/init.sql` 脚本，这将创建全部 11 张数仓表。

### 4. 运行爬虫
```bash
# 单城市测试运行
python crawler.py --city 德阳 --year 2025

# 全量运行（21个城市）
python crawler.py
```

### 5. 执行 ETL 调度
```bash
# 一次性全量跑批
python scheduler.py

# 开启定时自动调度（默认每天凌晨 02:00 执行）
python scheduler.py --schedule
```

## ✨ 项目亮点
- ✅ **四层标准数仓**：ODS→DWD→DWS→ADS，职责边界清晰，数据流转全程可追溯。
- ✅ **严谨的数据质量管控**：只标记异常值而不暴力删除，完整保留数据审计链条。
- ✅ **完善的 ETL 日志系统**：每次处理结果同步记录到数据库 + 本地文件，支持历史问题回溯。
- ✅ **窗口函数高级应用**：运用 `RANK` 实现城市排名，`LAG` 实现同比/环比分析。
- ✅ **自动化生产调度**：支持 `schedule` 定时任务，零成本模拟生产级数仓调度。
- ✅ **断点续爬支持**：爬虫具备中途中断恢复能力，确保 21 个城市数据长期稳定采集。

## 📂 项目目录结构

```text
四川空气质量爬虫项目/
├── crawler.py              # 数据采集模块 (爬虫)
├── ods_loader.py           # ODS层原始数据入库
├── dwd_cleaner.py          # DWD层数据清洗与质量控制
├── dws_aggregator.py       # DWS层多维聚合计算
├── ads_builder.py          # ADS层业务指标构建
├── scheduler.py            # 数据流水线调度入口
├── etl_logger.py           # 日志写入与记录工具
├── config.py               # 全局配置 (密码/数据库连接)
├── requirements.txt        # 项目 Python 依赖清单
├── .gitignore              # Git 忽略文件规则
├── data/                   # 爬虫采集的本地 CSV 数据存储目录
│   └── sichuan_air_quality_all.csv
├── logs/                   # ETL 运行日志文件夹
└── README.md               # 项目说明文件
```

