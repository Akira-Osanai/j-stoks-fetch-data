"""
財務データ取得専用スクリプト
Yahoo Financeから財務諸表データを取得・分析します
"""

import pandas as pd
import sys
from pathlib import Path
from typing import List, Tuple, Optional, Union, Dict, Any

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from scripts.data_downloaders import JPXDataDownloader, YahooFinanceDownloader
from scripts.data_processors import FinancialDataProcessor, DataExporter


def fetch_financial_data_for_tickers(ticker_list: List[Union[int, str]]) -> Dict[str, Any]:
    """複数銘柄の財務データを一括取得"""
    yahoo_downloader = YahooFinanceDownloader()
    financial_processor = FinancialDataProcessor()
    data_exporter = DataExporter()
    
    all_financial_data = {}
    all_company_info = {}
    all_dividend_data = {}
    all_analyst_data = {}
    all_holders_data = {}
    all_ratios = {}
    
    print(f"財務データを取得中... {len(ticker_list)}銘柄")
    
    for i, ticker in enumerate(ticker_list):
        print(f"処理中: {ticker} ({i+1}/{len(ticker_list)})")
        
        try:
            # 財務諸表データを取得
            financial_data = yahoo_downloader.get_financial_data(ticker)
            all_financial_data[ticker] = financial_data
            
            # 企業基本情報と配当データは専用スクリプトで処理するため削除
            # company_info = yahoo_downloader.get_company_info(ticker)
            # all_company_info[ticker] = company_info
            
            # dividend_data = yahoo_downloader.get_dividend_data(ticker)
            # all_dividend_data[ticker] = dividend_data
            
            # アナリストデータは専用スクリプトで処理するため削除
            # analyst_data = yahoo_downloader.get_analyst_data(ticker)
            # all_analyst_data[ticker] = analyst_data
            
            # 株主データを取得
            holders_data = yahoo_downloader.get_holders_data(ticker)
            all_holders_data[ticker] = holders_data
            
            # 財務比率を計算
            ratios = financial_processor.calculate_financial_ratios(financial_data)
            all_ratios[ticker] = ratios
            
            print(f"  ✓ {ticker} のデータ取得完了")
            
        except Exception as e:
            print(f"  ✗ {ticker} のデータ取得に失敗: {e}")
            continue
    
    return {
        'financial_data': all_financial_data,
        'holders_data': all_holders_data,
        'ratios': all_ratios
    }


def process_and_save_financial_data(data_dict: Dict[str, Any]) -> List[str]:
    """財務データを処理してCSVファイルに保存"""
    financial_processor = FinancialDataProcessor()
    data_exporter = DataExporter()
    
    saved_files = []
    
    # 各銘柄のデータを個別に保存
    for ticker in data_dict['ratios'].keys():
        print(f"銘柄 {ticker} のデータを保存中...")
        
        # 財務比率を保存
        if ticker in data_dict['ratios']:
            ratios = data_dict['ratios'][ticker]
            ratios_list = []
            for ratio_name, value in ratios.items():
                ratios_list.append({
                    'ticker': ticker,
                    'ratio': ratio_name,
                    'value': value
                })
            ratios_df = pd.DataFrame(ratios_list)
            file_path = data_exporter.save_to_csv(ratios_df, "financial_ratios", "financial_data", ticker)
            saved_files.append(file_path)
    
    # 各銘柄の財務諸表を個別に保存
    for ticker, financial_data in data_dict['financial_data'].items():
        try:
            processed_financials = financial_processor.process_financials(financial_data)
            
            # 損益計算書
            if 'income_statement' in processed_financials:
                file_path = data_exporter.save_to_csv(
                    processed_financials['income_statement'], 
                    "income_statement",
                    "financial_data",
                    ticker
                )
                saved_files.append(file_path)
            
            # 貸借対照表
            if 'balance_sheet' in processed_financials:
                file_path = data_exporter.save_to_csv(
                    processed_financials['balance_sheet'], 
                    "balance_sheet",
                    "financial_data",
                    ticker
                )
                saved_files.append(file_path)
            
            # キャッシュフロー計算書
            if 'cashflow' in processed_financials:
                file_path = data_exporter.save_to_csv(
                    processed_financials['cashflow'], 
                    "cashflow",
                    "financial_data",
                    ticker
                )
                saved_files.append(file_path)
                
        except Exception as e:
            print(f"  ✗ {ticker} の財務諸表処理に失敗: {e}")
            continue
    
    return saved_files


def create_financial_summary(data_dict: Dict[str, Any]) -> pd.DataFrame:
    """財務データのサマリーを作成"""
    summary_data = []
    
    for ticker in data_dict['company_info'].keys():
        try:
            company_info = data_dict['company_info'][ticker]
            ratios = data_dict['ratios'].get(ticker, {})
            
            summary = {
                'ticker': ticker,
                'company_name': company_info.get('company_name', ''),
                'sector': company_info.get('sector', ''),
                'industry': company_info.get('industry', ''),
                'market_cap': company_info.get('market_cap', 0),
                'pe_ratio': ratios.get('pe_ratio', 0),
                'price_to_book': ratios.get('price_to_book', 0),
                'return_on_equity': ratios.get('return_on_equity', 0),
                'debt_to_equity': ratios.get('debt_to_equity', 0),
                'revenue_growth': ratios.get('revenue_growth', 0),
                'profit_margin': ratios.get('profit_margin', 0)
            }
            
            summary_data.append(summary)
            
        except Exception as e:
            print(f"  ✗ {ticker} のサマリー作成に失敗: {e}")
            continue
    
    return pd.DataFrame(summary_data)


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


def main():
    """メイン処理"""
    # ticker_list.csvから銘柄コードを読み込み（ない場合はdata_j.xlsから取得）
    ticker_list = load_ticker_list()
    
    print("=== 財務データ取得開始 ===")
    
    # 財務データを取得
    financial_data = fetch_financial_data_for_tickers(ticker_list)
    
    # データを処理して保存
    saved_files = process_and_save_financial_data(financial_data)
    
    # 財務サマリーを作成
    summary_df = create_financial_summary(financial_data)
    
    # サマリーを保存
    data_exporter = DataExporter()
    summary_file = data_exporter.save_to_csv(summary_df, "financial_summary", "summary")
    saved_files.append(summary_file)
    
    print(f"\n=== 処理完了 ===")
    print(f"保存されたファイル数: {len(saved_files)}")
    print("保存されたファイル:")
    for file_path in saved_files:
        print(f"  - {file_path}")
    
    # サマリーを表示
    print("\n=== 財務サマリー ===")
    print(summary_df.to_string(index=False))
    
    return financial_data, saved_files


if __name__ == "__main__":
    financial_data, saved_files = main()
