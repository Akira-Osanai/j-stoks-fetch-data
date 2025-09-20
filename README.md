# 日本株価データ取得システム

## 概要

このプロジェクトは、Yahoo Finance APIを活用して日本に上場する約4000社の株価データ、財務データ、テクニカル指標、ニュース・センチメントデータを効率的に取得・管理するシステムです。銘柄コード別に整理されたディレクトリ構造で、投資分析に必要な多様なデータを一元管理できます。

## 特徴

- **自動データ取得**: JPXサイトから最新の上場企業マスターデータを自動ダウンロード
- **銘柄別管理**: 各銘柄のデータを独立したディレクトリで管理
- **多様なデータ**: 株価、財務諸表、企業情報、配当データ、テクニカル指標、ニュース・センチメントを統合取得
- **ブラウザフィンガープリント対策**: `curl-cffi`による安定したデータ取得
- **業種別・市場別絞り込み**: 投資戦略に応じた銘柄選択
- **キャッシュ機能**: 今日すでに取得済みのデータはスキップして高速処理
- **柔軟な銘柄指定**: `ticker_list.csv`または`data_j.xls`から銘柄を取得

## 必要なライブラリ

```python
import pandas as pd
import numpy as np 
import datetime 
import yfinance as yf
from dateutil.relativedelta import relativedelta
import matplotlib.pyplot as plt
import japanize_matplotlib  # 日本語表示対応（オプション）
from curl_cffi import requests  # ブラウザフィンガープリント対策
import openpyxl  # Excelファイル読み込み
import xlrd  # .xlsファイル読み込み
```

## セットアップ

### 1. uvのインストール

uvは高速なPythonパッケージマネージャーです。以下のコマンドでインストールできます：

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. 依存関係のインストール

```bash
# Python 3.13で仮想環境を作成
uv venv --python 3.13

# プロジェクトの依存関係をインストール
uv sync

# 開発用依存関係も含めてインストール
uv sync --extra dev

# 日本語表示対応（オプション）
uv sync --extra japanese
```

## 使用方法

### 基本的な使用方法

#### 統合実行（推奨）

```bash
# すべてのデータを取得
uv run python main.py

# 株価データのみ取得
uv run python main.py --mode stock

# 財務データのみ取得
uv run python main.py --mode financial

# 企業基本情報・配当データのみ取得
uv run python main.py --mode company_dividend

# アナリスト予測データのみ取得
uv run python main.py --mode analyst

# テクニカル指標データのみ取得
uv run python main.py --mode technical

# ニュース・センチメントデータのみ取得
uv run python main.py --mode news

# 特定の銘柄のみ取得
uv run python main.py --tickers 7203 8306 9984
```

#### 個別実行

```bash
# 株価データを取得（銘柄別に保存）
uv run python scripts/japan_stocks_fetcher.py

# 財務データを取得（銘柄別に保存）
uv run python scripts/financial_data_fetcher.py

# 企業基本情報・配当データを取得
uv run python scripts/company_dividend_fetcher.py

# アナリスト予測データを取得
uv run python scripts/analyst_data_fetcher.py

# テクニカル指標データを取得
uv run python scripts/technical_indicators_fetcher.py

# ニュース・センチメントデータを取得
uv run python scripts/news_sentiment_fetcher.py
```

## スクリプト構成

### メインスクリプト

#### `main.py`
統合実行スクリプト。すべてのデータ取得機能を統合的に実行します。

**実行モード:**
- `all`: すべてのデータを取得（デフォルト）
- `stock`: 株価データのみ
- `financial`: 財務データのみ
- `company_dividend`: 企業基本情報・配当データのみ
- `analyst`: アナリスト予測データのみ
- `technical`: テクニカル指標データのみ
- `news`: ニュース・センチメントデータのみ

### データ取得スクリプト

#### `scripts/japan_stocks_fetcher.py`
**目的**: 株価データの取得・処理・保存

**処理内容:**
- Yahoo Financeから株価データを取得
- 移動平均線、ボリンジャーバンド等の基本指標を計算
- ピボットテーブルを作成して銘柄別に整理
- 銘柄別ディレクトリにCSVファイルとして保存

**出力ファイル:**
- `output/銘柄コード/stock_data/stock_data.csv`: 株価データ
- `output/銘柄コード/stock_data/pivot_data.csv`: ピボットテーブル

#### `scripts/financial_data_fetcher.py`
**目的**: 財務諸表データの取得・処理・保存

**処理内容:**
- Yahoo Financeから財務諸表データを取得
- 損益計算書、貸借対照表、キャッシュフロー計算書を処理
- 財務比率（PER、PBR、ROE等）を計算
- 銘柄別ディレクトリにCSVファイルとして保存

**出力ファイル:**
- `output/銘柄コード/financial_data/income_statement.csv`: 損益計算書
- `output/銘柄コード/financial_data/balance_sheet.csv`: 貸借対照表
- `output/銘柄コード/financial_data/cashflow.csv`: キャッシュフロー計算書
- `output/銘柄コード/financial_data/financial_ratios.csv`: 財務比率

#### `scripts/company_dividend_fetcher.py`
**目的**: 企業基本情報・配当データの取得・分析・保存

**処理内容:**
- 企業基本情報（会社名、業種、従業員数、時価総額等）を取得
- 配当履歴データを取得・分析
- 企業規模分類、業種詳細分類、配当頻度分析を実行
- 配当成長率、配当の一貫性スコアを計算

**出力ファイル:**
- `output/銘柄コード/company_info/company_info.csv`: 企業基本情報
- `output/銘柄コード/dividend_data/dividend_data.csv`: 配当履歴データ
- `output/銘柄コード/dividend_data/dividend_analysis.csv`: 配当分析結果

#### `scripts/analyst_data_fetcher.py`
**目的**: アナリスト予測データの取得・分析・保存

**処理内容:**
- アナリスト推奨データを取得・分析
- 業績予想データを取得・分析
- 価格目標データを取得・分析
- 推奨の傾向、合意度、価格目標の分布を分析

**出力ファイル:**
- `output/銘柄コード/analyst_data/recommendations.csv`: アナリスト推奨データ
- `output/銘柄コード/analyst_data/earnings_forecasts.csv`: 業績予想データ
- `output/銘柄コード/analyst_data/price_targets.csv`: 価格目標データ

#### `scripts/technical_indicators_fetcher.py`
**目的**: テクニカル指標データの計算・分析・保存

**処理内容:**
- 株価データから各種テクニカル指標を計算
- 移動平均線（SMA、EMA）、MACD、RSI、ボリンジャーバンド等を計算
- ストキャスティクス、ウィリアムズ%R、ATR等を計算
- テクニカルシグナル（買い・売り・中立）を分析

**出力ファイル:**
- `output/銘柄コード/technical_indicators/technical_indicators.csv`: テクニカル指標データ
- `output/銘柄コード/technical_indicators/technical_signals.csv`: シグナル分析結果

#### `scripts/news_sentiment_fetcher.py`
**目的**: ニュース・センチメントデータの取得・分析・保存

**処理内容:**
- Yahoo Financeからニュースデータを取得
- 日本語・英語キーワードによるセンチメント分析を実行
- ニュース頻度、多様性、最近のトレンドを分析
- ポジティブ・ネガティブ・ニュートラルの分類とスコア計算

**出力ファイル:**
- `output/銘柄コード/news_sentiment/news_data.csv`: ニュースデータ
- `output/銘柄コード/news_sentiment/news_analysis.csv`: センチメント分析結果

### 共通モジュール

#### `scripts/data_downloaders.py`
**目的**: 各種データソースからのデータ取得

**主要クラス:**
- `JPXDataDownloader`: JPXサイトからの上場企業マスターデータ取得
- `YahooFinanceDownloader`: Yahoo Financeからの各種データ取得

#### `scripts/data_processors.py`
**目的**: データの処理・分析・エクスポート

**主要クラス:**
- `StockDataProcessor`: 株価データの処理
- `FinancialDataProcessor`: 財務データの処理
- `CompanyDividendProcessor`: 企業・配当データの処理
- `DataExporter`: CSVファイルへのエクスポート

## 出力ディレクトリ構造

```
output/
├── 7203/                    # トヨタ自動車
│   ├── company_info/        # 企業基本情報
│   │   └── company_info.csv
│   ├── dividend_data/       # 配当データ
│   │   ├── dividend_data.csv
│   │   └── dividend_analysis.csv
│   ├── financial_data/      # 財務諸表データ
│   │   ├── balance_sheet.csv
│   │   ├── cashflow.csv
│   │   ├── financial_ratios.csv
│   │   └── income_statement.csv
│   ├── stock_data/          # 株価データ
│   │   ├── pivot_data.csv
│   │   └── stock_data.csv
│   ├── analyst_data/        # アナリスト予測データ
│   │   ├── recommendations.csv
│   │   ├── earnings_forecasts.csv
│   │   └── price_targets.csv
│   ├── technical_indicators/ # テクニカル指標データ
│   │   ├── technical_indicators.csv
│   │   └── technical_signals.csv
│   └── news_sentiment/      # ニュース・センチメントデータ
│       ├── news_data.csv
│       └── news_analysis.csv
├── 8306/                    # 三菱UFJFG
│   └── (同様の構造)
├── 9984/                    # ソフトバンクG
│   └── (同様の構造)
└── summary/                 # 全体サマリー
    ├── company_summary.csv
    ├── dividend_summary.csv
    ├── recommendation_summary.csv
    ├── earnings_summary.csv
    ├── price_target_summary.csv
    ├── technical_signals_summary.csv
    └── news_sentiment_summary.csv
```

## データ構造詳細

### 株価データ (`stock_data.csv`)
- **Date**: 日付
- **Open**: 始値
- **High**: 高値
- **Low**: 安値
- **Close**: 終値
- **Volume**: 出来高
- **Dividends**: 配当金
- **Stock Splits**: 株式分割
- **ticker**: 証券コード
- **銘柄名**: 会社名

### 財務データ

#### 損益計算書 (`income_statement.csv`)
- **Total Revenue**: 総収益
- **Cost Of Revenue**: 売上原価
- **Gross Profit**: 売上総利益
- **Operating Income**: 営業利益
- **Net Income**: 純利益
- **Earnings Per Share**: 1株当たり利益

#### 貸借対照表 (`balance_sheet.csv`)
- **Total Assets**: 総資産
- **Total Liabilities**: 総負債
- **Total Stockholder Equity**: 総株主資本
- **Cash And Cash Equivalents**: 現金及び現金同等物
- **Total Debt**: 総負債

#### キャッシュフロー計算書 (`cashflow.csv`)
- **Operating Cash Flow**: 営業キャッシュフロー
- **Investing Cash Flow**: 投資キャッシュフロー
- **Financing Cash Flow**: 財務キャッシュフロー
- **Free Cash Flow**: フリーキャッシュフロー

#### 財務比率 (`financial_ratios.csv`)
- **PER**: 株価収益率
- **PBR**: 株価純資産倍率
- **ROE**: 自己資本利益率
- **ROA**: 総資産利益率
- **Debt to Equity**: 負債対自己資本比率
- **Current Ratio**: 流動比率
- **Quick Ratio**: 当座比率

### 企業基本情報 (`company_info.csv`)
- **company_name**: 会社名
- **sector**: セクター
- **industry**: 業界
- **sector_category**: 業種詳細分類
- **market_cap**: 時価総額
- **market_cap_billion**: 時価総額（億円単位）
- **employees**: 従業員数
- **company_size**: 企業規模分類（小規模・中規模・大規模・超大規模）
- **estimated_market**: 上場市場推定（プライム・スタンダード・グロース）
- **country**: 国
- **website**: ウェブサイト

### 配当データ

#### 配当履歴 (`dividend_data.csv`)
- **date**: 配当日
- **dividend**: 配当金額
- **ticker**: 証券コード

#### 配当分析 (`dividend_analysis.csv`)
- **ticker**: 証券コード
- **has_dividends**: 配当の有無
- **total_dividends**: 総配当額
- **dividend_yield**: 配当利回り
- **dividend_frequency**: 配当頻度（四半期・半期・年1回・不定期）
- **dividend_growth_rate**: 配当成長率（年率）
- **dividend_consistency**: 配当の一貫性スコア
- **dividend_count**: 配当回数
- **average_dividend**: 平均配当額

### アナリスト予測データ

#### 推奨データ (`recommendations.csv`)
- **strongBuy**: 強気買い推奨数
- **buy**: 買い推奨数
- **hold**: 中立推奨数
- **sell**: 売り推奨数
- **strongSell**: 強気売り推奨数

#### 業績予想 (`earnings_forecasts.csv`)
- **date**: 予想日
- **revenue_estimate**: 売上予想
- **earnings_estimate**: 利益予想
- **revenue_actual**: 売上実績
- **earnings_actual**: 利益実績

#### 価格目標 (`price_targets.csv`)
- **date**: 目標設定日
- **target_price**: 目標株価
- **current_price**: 現在株価
- **upside_potential**: 上昇余地

### テクニカル指標データ

#### テクニカル指標 (`technical_indicators.csv`)
- **Date**: 日付
- **Open**: 始値
- **High**: 高値
- **Low**: 安値
- **Close**: 終値
- **Volume**: 出来高
- **SMA_5, SMA_10, SMA_20, SMA_50, SMA_100, SMA_200**: 単純移動平均線
- **EMA_12, EMA_26, EMA_50**: 指数移動平均線
- **MACD**: MACDライン
- **MACD_Signal**: MACDシグナル
- **MACD_Histogram**: MACDヒストグラム
- **RSI**: 相対力指数
- **BB_Upper, BB_Middle, BB_Lower**: ボリンジャーバンド
- **BB_Width**: バンド幅
- **BB_Position**: バンドポジション
- **Stoch_K, Stoch_D**: ストキャスティクス
- **Williams_R**: ウィリアムズ%R
- **ATR**: 平均真の範囲
- **Volume_SMA_10, Volume_SMA_20**: 出来高移動平均
- **Volume_Ratio**: 出来高比率
- **OBV**: オン・バランス・ボリューム

#### テクニカルシグナル (`technical_signals.csv`)
- **ticker**: 証券コード
- **trend_signal**: トレンドシグナル（強気・弱気・中立）
- **momentum_signal**: モメンタムシグナル（過熱・売られすぎ・強気・弱気・中立）
- **volatility_signal**: ボラティリティシグナル（高・中程度・低）
- **volume_signal**: 出来高シグナル（高出来高・通常・低出来高）
- **overall_signal**: 総合シグナル（買い・売り・中立）
- **current_price**: 現在価格
- **rsi**: RSI値
- **macd**: MACD値
- **bb_position**: ボリンジャーバンドポジション

### ニュース・センチメントデータ

#### ニュースデータ (`news_data.csv`)
- **uuid**: ニュースID
- **title**: タイトル
- **summary**: 要約
- **providerPublishTime**: 公開日時
- **publisher**: 出版社

#### センチメント分析 (`news_analysis.csv`)
- **ticker**: 証券コード
- **has_news**: ニュースの有無
- **total_news**: 総ニュース数
- **positive_news**: ポジティブニュース数
- **negative_news**: ネガティブニュース数
- **neutral_news**: ニュートラルニュース数
- **overall_sentiment**: 全体センチメント（positive・negative・neutral）
- **sentiment_score**: センチメントスコア（-1.0〜1.0）
- **confidence**: 信頼度スコア（0.0〜1.0）
- **recent_sentiment_trend**: 最近のセンチメントトレンド（improving・deteriorating・stable）
- **news_frequency**: ニュース頻度（high・medium・low）
- **recent_news_count**: 最近のニュース数（過去7日）
- **news_diversity**: ニュース多様性

## 業種分類

以下の17業種で分類されています：

- 食品
- 医薬品
- 情報通信・サービスその他
- 運輸・物流
- 建設・資材
- 小売
- 不動産
- 電機・精密
- 機械
- 鉄鋼・非鉄
- エネルギー資源
- 商社・卸売
- 金融（除く銀行）
- 電力・ガス
- 素材・化学
- 自動車・輸送機
- 銀行

## 市場分類

- プライム（内国株式）
- スタンダード（内国株式）
- グロース（内国株式）

## プロジェクト構造

```
j-stoks-fetch-data/
├── README.md
├── pyproject.toml
├── .python-version
├── .gitignore
├── main.py                          # メインスクリプト（統合実行）
├── data/
│   ├── data_j.xls                   # JPXからダウンロードしたExcelファイル
│   └── ticker_list.csv              # 銘柄リスト（オプション）
├── scripts/                         # 個別スクリプト
│   ├── data_downloaders.py          # データダウンロード機能
│   ├── data_processors.py           # データ処理・エクスポート機能
│   ├── japan_stocks_fetcher.py      # 株価データ取得
│   ├── financial_data_fetcher.py    # 財務データ取得
│   ├── company_dividend_fetcher.py  # 企業基本情報・配当データ取得
│   ├── analyst_data_fetcher.py      # アナリスト予測データ取得
│   ├── technical_indicators_fetcher.py # テクニカル指標データ取得
│   └── news_sentiment_fetcher.py    # ニュース・センチメントデータ取得
├── output/                          # 出力データ用ディレクトリ
│   ├── 銘柄コード/                  # 各銘柄のデータ
│   └── summary/                     # 全体サマリー
└── .venv/                          # 仮想環境（uv管理）
```

## 注意事項

- 全企業の株価を一括取得する場合、約1時間半の処理時間がかかります
- Yahoo Finance APIの利用規約を遵守してください
- データの取得頻度に注意し、サーバーに負荷をかけないよう配慮してください
- **ブラウザフィンガープリント対策**: `curl-cffi`を使用してChromeセッションを模倣し、Yahoo Financeのアクセス制限を回避しています
- 生成されたデータは`output/`ディレクトリに銘柄別に保存されます
- データファイルは`.gitignore`で管理され、Gitには追跡されません
- **キャッシュ機能**: 今日すでに取得済みのデータはスキップして高速処理を実現
- **柔軟な銘柄指定**: `ticker_list.csv`がない場合は`data_j.xls`から自動取得

## ライセンス

このプロジェクトは教育・研究目的で作成されています。商用利用の際は、各APIの利用規約をご確認ください。