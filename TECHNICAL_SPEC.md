# 技術仕様書

## システム概要

日本株価データ取得システムは、Yahoo Finance APIを活用して日本株式市場の包括的なデータを取得・分析するシステムです。6つの主要なデータソースから情報を収集し、投資判断に必要な多様な分析を提供します。

## アーキテクチャ

### システム構成

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Sources  │    │  Data Fetchers  │    │ Data Processors │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ Yahoo Finance   │───▶│ japan_stocks_   │───▶│ StockData       │
│ JPX Website     │    │ fetcher.py      │    │ Processor       │
│ News APIs       │    │ financial_data_ │    │ FinancialData   │
│                 │    │ fetcher.py      │    │ Processor       │
│                 │    │ company_        │    │ CompanyDividend │
│                 │    │ dividend_       │    │ Processor       │
│                 │    │ fetcher.py      │    │ TechnicalIndicators │
│                 │    │ analyst_data_   │    │ Calculator      │
│                 │    │ fetcher.py      │    │ SentimentAnalyzer │
│                 │    │ technical_      │    │                 │
│                 │    │ indicators_     │    │                 │
│                 │    │ fetcher.py      │    │                 │
│                 │    │ news_sentiment_ │    │                 │
│                 │    │ fetcher.py      │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Data Export   │
                       │   (CSV Files)   │
                       └─────────────────┘
```

### データフロー

1. **データ取得**: 各フェッチャーがYahoo Financeからデータを取得
2. **データ処理**: プロセッサーがデータを分析・計算
3. **データ保存**: エクスポーターがCSVファイルとして保存
4. **キャッシュ管理**: 今日取得済みのデータはスキップ

## データソース詳細

### Yahoo Finance API

#### 利用可能なデータ
- **株価データ**: 日次OHLCVデータ
- **財務諸表**: 損益計算書、貸借対照表、キャッシュフロー計算書
- **企業情報**: 基本情報、業種、従業員数等
- **配当データ**: 配当履歴、配当金額
- **アナリストデータ**: 推奨、業績予想、価格目標
- **ニュースデータ**: 企業関連ニュース

#### アクセス制限対策
- **curl-cffi**: Chromeセッションを模倣してフィンガープリント対策
- **セッション管理**: 同一セッションで複数リクエストを実行
- **レート制限**: 適切な間隔でリクエストを実行

### JPX（日本取引所グループ）

#### データ取得
- **上場企業マスターデータ**: 全上場企業の基本情報
- **自動ダウンロード**: 毎日最新データを取得
- **キャッシュ機能**: 今日取得済みの場合はスキップ

## データ処理詳細

### 株価データ処理

#### 基本データ
```python
# 取得データ
- Date: 日付
- Open: 始値
- High: 高値
- Low: 安値
- Close: 終値
- Volume: 出来高
- Dividends: 配当金
- Stock Splits: 株式分割
```

#### ピボットテーブル作成
```python
# 銘柄別に整理
df_pivot = df.pivot(index='Date', columns='銘柄名', values='Close')
```

### 財務データ処理

#### 財務比率計算
```python
# 主要財務比率
PER = 時価総額 / 純利益
PBR = 時価総額 / 純資産
ROE = 純利益 / 自己資本
ROA = 純利益 / 総資産
負債対自己資本比率 = 総負債 / 自己資本
流動比率 = 流動資産 / 流動負債
当座比率 = 当座資産 / 流動負債
```

#### 成長率計算
```python
# 売上成長率
売上成長率 = (当期売上 - 前期売上) / 前期売上 * 100

# 利益成長率
利益成長率 = (当期純利益 - 前期純利益) / 前期純利益 * 100
```

### テクニカル指標計算

#### 移動平均線
```python
# 単純移動平均
SMA = Σ(終値) / 期間

# 指数移動平均
EMA = α * 終値 + (1-α) * 前日EMA
α = 2 / (期間 + 1)
```

#### MACD
```python
# MACDライン
MACD = EMA(12) - EMA(26)

# シグナルライン
Signal = EMA(9) of MACD

# ヒストグラム
Histogram = MACD - Signal
```

#### RSI
```python
# 相対力指数
RS = 平均上昇幅 / 平均下降幅
RSI = 100 - (100 / (1 + RS))
```

#### ボリンジャーバンド
```python
# 中央線
Middle = SMA(20)

# 標準偏差
Std = StandardDeviation(20)

# 上下バンド
Upper = Middle + (Std * 2)
Lower = Middle - (Std * 2)
```

### センチメント分析

#### キーワードベース分析
```python
# ポジティブキーワード
positive_keywords = [
    '上昇', '成長', '好調', '改善', '増加', '利益', '成功',
    'breakthrough', 'growth', 'profit', 'success', 'positive'
]

# ネガティブキーワード
negative_keywords = [
    '下落', '減少', '悪化', '損失', '失敗', '売り', '弱気',
    'decline', 'loss', 'negative', 'weak', 'decrease'
]
```

#### センチメントスコア計算
```python
# スコア計算
sentiment_score = (positive_count - negative_count) / total_keywords

# 信頼度計算
confidence = min(total_keywords / 10, 1.0)
```

## パフォーマンス最適化

### キャッシュ機能

#### ファイルベースキャッシュ
```python
def _is_file_updated_today(self, file_path: str) -> bool:
    """ファイルが今日更新されているかチェック"""
    if not os.path.exists(file_path):
        return False
    
    file_time = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))
    today = datetime.datetime.now().date()
    return file_time.date() == today
```

#### キャッシュ戦略
- **日次キャッシュ**: 今日取得済みのデータはスキップ
- **ファイルベース**: ディスク上のファイルでキャッシュ管理
- **自動更新**: 翌日は自動的に再取得

### 並列処理

#### 銘柄別並列処理
```python
# 各銘柄を独立して処理
for ticker in ticker_list:
    try:
        # データ取得・処理
        process_ticker_data(ticker)
    except Exception as e:
        # エラーハンドリング
        continue
```

#### エラーハンドリング
- **個別銘柄エラー**: 1つの銘柄でエラーが発生しても処理継続
- **ログ出力**: エラー詳細をログに記録
- **リトライ機能**: 一時的なエラーに対する再試行

## データ品質管理

### データ検証

#### 必須フィールドチェック
```python
def validate_data(df: pd.DataFrame, required_columns: List[str]) -> bool:
    """データの必須フィールドをチェック"""
    missing_columns = set(required_columns) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")
    return True
```

#### データ型検証
```python
def validate_data_types(df: pd.DataFrame, schema: Dict[str, str]) -> bool:
    """データ型を検証"""
    for column, expected_type in schema.items():
        if column in df.columns:
            actual_type = str(df[column].dtype)
            if expected_type not in actual_type:
                raise ValueError(f"Column {column} has wrong type: {actual_type}")
    return True
```

### エラーハンドリング

#### 外部APIエラー
```python
try:
    data = yahoo_downloader.get_data(ticker)
except HTTPError as e:
    if e.response.status_code == 404:
        print(f"Data not found for {ticker}")
    elif e.response.status_code == 429:
        print("Rate limit exceeded, waiting...")
        time.sleep(60)
    else:
        raise
```

#### データ処理エラー
```python
try:
    processed_data = processor.process(raw_data)
except Exception as e:
    print(f"Processing error for {ticker}: {e}")
    # デフォルト値で継続
    processed_data = get_default_data()
```

## セキュリティ

### APIキー管理
- **環境変数**: 機密情報は環境変数で管理
- **設定ファイル**: 設定は`pyproject.toml`で管理
- **バージョン管理**: 機密情報はGitに含めない

### データ保護
- **ローカル保存**: データはローカルにのみ保存
- **暗号化**: 機密データは必要に応じて暗号化
- **アクセス制御**: ファイル権限でアクセス制御

## 監視・ログ

### ログ機能
```python
import logging

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)
```

### 進捗表示
```python
# 処理進捗の表示
for i, ticker in enumerate(ticker_list):
    print(f"処理中: {ticker} ({i+1}/{len(ticker_list)})")
    # 処理実行
    print(f"  ✓ {ticker} のデータ取得完了")
```

### エラー監視
```python
# エラー統計
error_count = 0
success_count = 0

for ticker in ticker_list:
    try:
        process_ticker(ticker)
        success_count += 1
    except Exception as e:
        error_count += 1
        logger.error(f"Error processing {ticker}: {e}")

print(f"処理完了: 成功 {success_count}, エラー {error_count}")
```

## 拡張性

### 新しいデータソースの追加
1. `data_downloaders.py`に新しいダウンローダークラスを追加
2. `data_processors.py`に新しいプロセッサークラスを追加
3. 専用のフェッチャースクリプトを作成
4. `main.py`に新しいモードを追加

### 新しい指標の追加
1. `TechnicalIndicatorsCalculator`に新しい計算メソッドを追加
2. `calculate_all_indicators`メソッドに新しい指標を追加
3. 必要に応じてデータベーススキーマを更新

### 新しい分析機能の追加
1. 新しいプロセッサークラスを作成
2. 分析ロジックを実装
3. 結果をCSVファイルとして出力

## トラブルシューティング

### よくある問題

#### Yahoo Financeアクセスエラー
```bash
# 解決方法
1. curl-cffiが正しくインストールされているか確認
2. インターネット接続を確認
3. プロキシ設定を確認
```

#### メモリ不足エラー
```bash
# 解決方法
1. 処理する銘柄数を減らす
2. メモリ使用量を監視
3. バッチサイズを調整
```

#### データ取得エラー
```bash
# 解決方法
1. ログを確認してエラー原因を特定
2. ネットワーク接続を確認
3. API制限に達していないか確認
```

### デバッグ方法

#### ログレベル設定
```python
# デバッグログを有効化
logging.getLogger().setLevel(logging.DEBUG)
```

#### 個別銘柄テスト
```python
# 特定の銘柄でテスト
test_ticker = 7203
data = yahoo_downloader.get_stock_data([test_ticker])
```

#### データ検証
```python
# データの内容を確認
print(df.head())
print(df.info())
print(df.describe())
```

## 今後の拡張予定

### 短期（1-3ヶ月）
- より多くのテクニカル指標の追加
- センチメント分析の精度向上
- リアルタイムデータ取得機能

### 中期（3-6ヶ月）
- データベース連携機能
- Web APIの提供
- ダッシュボード機能

### 長期（6ヶ月以上）
- 機械学習による予測機能
- クラウド対応
- 大規模データ処理機能
