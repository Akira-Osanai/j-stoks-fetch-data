"""
日本株価データ取得メインスクリプト
Yahoo Finance APIを使用して日本株の株価データを取得します
"""

import pandas as pd
import sys
from pathlib import Path
from typing import List, Tuple, Optional, Union

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from scripts.data_downloaders import JPXDataDownloader, YahooFinanceDownloader
from scripts.data_processors import StockDataProcessor, FinancialDataProcessor, DataExporter

# 日本語フォント設定（オプション）
try:
    import japanize_matplotlib
except ImportError:
    # テスト環境などでjapanize_matplotlibが利用できない場合
    pass


def load_master_data(file_path: Optional[str] = None) -> pd.DataFrame:
    """上場企業マスターデータを読み込み（自動ダウンロード対応）"""
    jpx_downloader = JPXDataDownloader()
    
    if file_path is None:
        # 自動ダウンロードを試行
        try:
            file_path = jpx_downloader.download_master_data()
        except Exception as e:
            print(f"自動ダウンロードに失敗: {e}")
            # デフォルトパスを試行
            file_path = "data/data_j.xls"
            if not os.path.exists(file_path):
                raise Exception("上場企業マスターデータファイルが見つかりません。手動でダウンロードしてください。")
    
    df_master = pd.read_excel(file_path)
    return df_master


def filter_by_sector_and_market(
    df_master: pd.DataFrame, 
    sector: Optional[List[str]] = None, 
    market: Optional[List[str]] = None
) -> List[int]:
    """業種・市場別で企業を絞り込み"""
    if sector is None:
        sector = ['エネルギー資源']
    if market is None:
        market = ['プライム（内国株式）']
    
    filtered_df = df_master[
        (df_master['市場・商品区分'].isin(market)) & 
        (df_master['17業種区分'].isin(sector))
    ]
    
    return filtered_df['コード'].tolist()


def load_ticker_list(file_path: str = "data/ticker_list.csv") -> List[Union[int, str]]:
    """ticker_list.csvから銘柄コードを読み込み、ない場合はdata_j.xlsから取得"""
    try:
        df = pd.read_csv(file_path)
        return df['コード'].tolist()
    except FileNotFoundError:
        print(f"警告: {file_path} が見つかりません。data_j.xlsから銘柄を取得します。")
        # data_j.xlsから銘柄を取得（有効な銘柄のみフィルタリング）
        jpx_downloader = JPXDataDownloader()
        master_data_path = jpx_downloader.download_master_data()
        df_master = pd.read_excel(master_data_path)
        # プライム市場の銘柄のみを取得（より安全）
        prime_stocks = df_master[df_master['市場・商品区分'] == 'プライム（内国株式）']
        return prime_stocks['コード'].head(10).tolist()  # 最初の10銘柄のみ
    except Exception as e:
        print(f"警告: {file_path} の読み込みに失敗しました: {e}。data_j.xlsから銘柄を取得します。")
        # data_j.xlsから銘柄を取得（有効な銘柄のみフィルタリング）
        jpx_downloader = JPXDataDownloader()
        master_data_path = jpx_downloader.download_master_data()
        df_master = pd.read_excel(master_data_path)
        # プライム市場の銘柄のみを取得（より安全）
        prime_stocks = df_master[df_master['市場・商品区分'] == 'プライム（内国株式）']
        return prime_stocks['コード'].head(10).tolist()  # 最初の10銘柄のみ


def main() -> Tuple[pd.DataFrame, pd.DataFrame, str, str]:
    """メイン処理"""
    # データダウンローダーとプロセッサーを初期化
    yahoo_downloader = YahooFinanceDownloader()
    stock_processor = StockDataProcessor()
    data_exporter = DataExporter()
    
    # マスターデータの読み込み（自動ダウンロード）
    df_master = load_master_data()
    
    # ticker_list.csvから銘柄コードを読み込み（ない場合はdata_j.xlsから取得）
    ticker_list = load_ticker_list()
    
    # 株価データの取得（増分更新）
    data = []
    for ticker in ticker_list:
        print(f"処理中: {ticker}")
        ticker_data = yahoo_downloader.get_stock_data_incremental(ticker)
        if not ticker_data.empty:
            data.append(ticker_data)
    
    # 空のデータをフィルタリング（404エラーでスキップされた銘柄）
    if not data:
        print("⚠️ 取得できるデータがありませんでした")
        return pd.DataFrame(), pd.DataFrame()
    
    # データの処理
    df = stock_processor.process_stock_data(data, df_master)
    
    # ピボットテーブルの作成
    df_pivot = stock_processor.create_pivot_table(df)
    
    # 各銘柄の株価データを個別に保存
    for ticker in df['ticker'].unique():
        ticker_data = df[df['ticker'] == ticker]
        ticker_pivot = ticker_data.pivot(index='Date', columns='銘柄名', values='Open').reset_index()
        
        # 生データを保存
        raw_file = data_exporter.save_to_csv(ticker_data, "stock_data", "stock_data", ticker)
        
        # ピボットデータを保存
        pivot_file = data_exporter.save_to_csv(ticker_pivot, "pivot_data", "stock_data", ticker)
    
    # 結果の表示
    print("取得した株価データ:")
    print(df.head())
    print("\nピボットテーブル:")
    print(df_pivot.head())
    
    return df, df_pivot


if __name__ == "__main__":
    df, df_pivot = main()
