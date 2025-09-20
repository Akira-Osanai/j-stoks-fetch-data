"""
企業基本情報・配当データ取得専用スクリプト
Yahoo Financeから詳細な企業基本情報と配当データを取得・分析します
"""

import pandas as pd
import sys
from pathlib import Path
from typing import List, Tuple, Optional, Union, Dict, Any
import numpy as np
from datetime import datetime, timedelta

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from scripts.data_downloaders import JPXDataDownloader, YahooFinanceDownloader
from scripts.data_processors import DataExporter


class CompanyInfoProcessor:
    """企業基本情報の処理・分析"""
    
    def __init__(self):
        pass
    
    def process_company_info(self, company_info: Dict[str, Any]) -> Dict[str, Any]:
        """企業基本情報を詳細に処理"""
        processed = company_info.copy()
        
        # 時価総額の計算（億円単位）
        if processed.get('market_cap'):
            processed['market_cap_billion'] = processed['market_cap'] / 1_000_000_000
        
        # 従業員数の分類
        employees = processed.get('employees', 0)
        if employees > 0:
            if employees < 50:
                processed['company_size'] = '小規模'
            elif employees < 300:
                processed['company_size'] = '中規模'
            elif employees < 1000:
                processed['company_size'] = '大規模'
            else:
                processed['company_size'] = '超大規模'
        else:
            processed['company_size'] = '不明'
        
        # 業種の詳細分類
        sector = processed.get('sector', '')
        industry = processed.get('industry', '')
        processed['sector_category'] = self._categorize_sector(sector, industry)
        
        # 上場市場の推定
        processed['estimated_market'] = self._estimate_market(processed)
        
        return processed
    
    def _categorize_sector(self, sector: str, industry: str) -> str:
        """業種を詳細に分類"""
        if not sector and not industry:
            return '不明'
        
        # 金融系
        if 'Financial' in sector or 'Bank' in industry or 'Insurance' in industry:
            return '金融'
        
        # 製造業
        if 'Consumer' in sector or 'Auto' in industry or 'Manufacturing' in industry:
            return '製造業'
        
        # IT・通信
        if 'Technology' in sector or 'Communication' in sector or 'Software' in industry:
            return 'IT・通信'
        
        # エネルギー・資源
        if 'Energy' in sector or 'Oil' in industry or 'Gas' in industry:
            return 'エネルギー・資源'
        
        # 不動産
        if 'Real Estate' in sector:
            return '不動産'
        
        # その他
        return 'その他'
    
    def _estimate_market(self, company_info: Dict[str, Any]) -> str:
        """時価総額から上場市場を推定"""
        market_cap = company_info.get('market_cap', 0)
        
        if market_cap > 100_000_000_000:  # 1兆円以上
            return 'プライム'
        elif market_cap > 10_000_000_000:  # 1000億円以上
            return 'プライム・スタンダード'
        elif market_cap > 1_000_000_000:  # 100億円以上
            return 'スタンダード'
        else:
            return 'グロース・スタンダード'


class DividendProcessor:
    """配当データの処理・分析"""
    
    def __init__(self):
        pass
    
    def process_dividend_data(self, dividend_data: pd.DataFrame, ticker: Union[int, str]) -> Dict[str, Any]:
        """配当データを詳細に分析"""
        if dividend_data.empty:
            return {
                'ticker': ticker,
                'has_dividends': False,
                'total_dividends': 0,
                'dividend_yield': 0,
                'dividend_frequency': 'なし',
                'last_dividend_date': None,
                'dividend_growth_rate': 0,
                'dividend_consistency': 0
            }
        
        # 基本統計（カラム名を修正）
        dividend_column = 'dividend' if 'dividend' in dividend_data.columns else 'Dividends'
        total_dividends = dividend_data[dividend_column].sum()
        dividend_count = len(dividend_data)
        
        # 配当利回りの計算（最新の株価が必要）
        current_price = 1000  # 仮の値、実際は株価データから取得
        dividend_yield = (total_dividends / current_price) * 100 if current_price > 0 else 0
        
        # 配当頻度の分析
        dividend_frequency = self._analyze_dividend_frequency(dividend_data)
        
        # 最新配当日
        last_dividend_date = dividend_data.index.max() if not dividend_data.empty else None
        
        # 配当成長率の計算
        dividend_growth_rate = self._calculate_dividend_growth(dividend_data)
        
        # 配当の一貫性
        dividend_consistency = self._calculate_dividend_consistency(dividend_data)
        
        return {
            'ticker': ticker,
            'has_dividends': True,
            'total_dividends': total_dividends,
            'dividend_yield': dividend_yield,
            'dividend_frequency': dividend_frequency,
            'last_dividend_date': last_dividend_date,
            'dividend_growth_rate': dividend_growth_rate,
            'dividend_consistency': dividend_consistency,
            'dividend_count': dividend_count,
            'average_dividend': total_dividends / dividend_count if dividend_count > 0 else 0
        }
    
    def _analyze_dividend_frequency(self, dividend_data: pd.DataFrame) -> str:
        """配当頻度を分析"""
        if dividend_data.empty:
            return 'なし'
        
        # 年別配当回数を計算
        if 'date' in dividend_data.columns:
            dividend_data['year'] = pd.to_datetime(dividend_data['date']).dt.year
        else:
            dividend_data['year'] = dividend_data.index.year
        yearly_dividends = dividend_data.groupby('year').size()
        
        avg_yearly = yearly_dividends.mean()
        
        if avg_yearly >= 4:
            return '四半期配当'
        elif avg_yearly >= 2:
            return '半期配当'
        elif avg_yearly >= 1:
            return '年1回配当'
        else:
            return '不定期配当'
    
    def _calculate_dividend_growth(self, dividend_data: pd.DataFrame) -> float:
        """配当成長率を計算"""
        if len(dividend_data) < 2:
            return 0.0
        
        # 年別配当総額を計算
        if 'date' in dividend_data.columns:
            dividend_data['year'] = pd.to_datetime(dividend_data['date']).dt.year
        else:
            dividend_data['year'] = dividend_data.index.year
        
        dividend_column = 'dividend' if 'dividend' in dividend_data.columns else 'Dividends'
        yearly_dividends = dividend_data.groupby('year')[dividend_column].sum()
        
        if len(yearly_dividends) < 2:
            return 0.0
        
        # 年率成長率を計算
        first_year = yearly_dividends.iloc[0]
        last_year = yearly_dividends.iloc[-1]
        years = len(yearly_dividends) - 1
        
        if first_year > 0 and years > 0:
            growth_rate = ((last_year / first_year) ** (1 / years)) - 1
            return growth_rate * 100
        else:
            return 0.0
    
    def _calculate_dividend_consistency(self, dividend_data: pd.DataFrame) -> float:
        """配当の一貫性を計算"""
        if dividend_data.empty:
            return 0.0
        
        # 年別配当回数を計算
        if 'date' in dividend_data.columns:
            dividend_data['year'] = pd.to_datetime(dividend_data['date']).dt.year
        else:
            dividend_data['year'] = dividend_data.index.year
        yearly_dividends = dividend_data.groupby('year').size()
        
        if len(yearly_dividends) == 0:
            return 0.0
        
        # 配当があった年数の割合
        total_years = dividend_data['year'].max() - dividend_data['year'].min() + 1
        dividend_years = len(yearly_dividends)
        
        return (dividend_years / total_years) * 100 if total_years > 0 else 0.0


def fetch_company_dividend_data(ticker_list: List[Union[int, str]]) -> Dict[str, Any]:
    """複数銘柄の企業基本情報・配当データを一括取得"""
    yahoo_downloader = YahooFinanceDownloader()
    company_processor = CompanyInfoProcessor()
    dividend_processor = DividendProcessor()
    
    all_company_info = {}
    all_dividend_data = {}
    all_dividend_analysis = {}
    
    print(f"企業基本情報・配当データを取得中... {len(ticker_list)}銘柄")
    
    for i, ticker in enumerate(ticker_list):
        print(f"処理中: {ticker} ({i+1}/{len(ticker_list)})")
        
        try:
            # 企業基本情報を取得
            company_info = yahoo_downloader.get_company_info(ticker)
            processed_company_info = company_processor.process_company_info(company_info)
            all_company_info[ticker] = processed_company_info
            
            # 配当データを取得
            dividend_data = yahoo_downloader.get_dividend_data(ticker)
            all_dividend_data[ticker] = dividend_data
            
            # 配当データを分析
            dividend_analysis = dividend_processor.process_dividend_data(dividend_data, ticker)
            all_dividend_analysis[ticker] = dividend_analysis
            
            print(f"  ✓ {ticker} のデータ取得完了")
            
        except Exception as e:
            print(f"  ✗ {ticker} のデータ取得に失敗: {e}")
            continue
    
    return {
        'company_info': all_company_info,
        'dividend_data': all_dividend_data,
        'dividend_analysis': all_dividend_analysis
    }


def process_and_save_company_dividend_data(data_dict: Dict[str, Any]) -> List[str]:
    """企業基本情報・配当データを処理してCSVファイルに保存"""
    data_exporter = DataExporter()
    saved_files = []
    
    # 各銘柄のデータを個別に保存
    for ticker in data_dict['company_info'].keys():
        print(f"銘柄 {ticker} のデータを保存中...")
        
        # 企業基本情報を保存
        if ticker in data_dict['company_info']:
            company_info = data_dict['company_info'][ticker]
            company_df = pd.DataFrame([company_info])
            file_path = data_exporter.save_to_csv(company_df, "company_info", "company_info", ticker)
            saved_files.append(file_path)
        
        # 配当データを保存
        if ticker in data_dict['dividend_data'] and not data_dict['dividend_data'][ticker].empty:
            dividend_data = data_dict['dividend_data'][ticker].copy()
            dividend_data['ticker'] = ticker
            file_path = data_exporter.save_to_csv(dividend_data, "dividend_data", "dividend_data", ticker)
            saved_files.append(file_path)
        
        # 配当分析データを保存
        if ticker in data_dict['dividend_analysis']:
            dividend_analysis = data_dict['dividend_analysis'][ticker]
            analysis_df = pd.DataFrame([dividend_analysis])
            file_path = data_exporter.save_to_csv(analysis_df, "dividend_analysis", "dividend_data", ticker)
            saved_files.append(file_path)
    
    # 全体サマリーを作成
    company_summary = create_company_summary(data_dict['company_info'])
    dividend_summary = create_dividend_summary(data_dict['dividend_analysis'])
    
    # サマリーを保存
    company_summary_file = data_exporter.save_to_csv(company_summary, "company_summary", "summary")
    dividend_summary_file = data_exporter.save_to_csv(dividend_summary, "dividend_summary", "summary")
    saved_files.extend([company_summary_file, dividend_summary_file])
    
    return saved_files


def create_company_summary(company_info_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """企業基本情報のサマリーを作成"""
    summary_list = []
    
    for ticker, info in company_info_dict.items():
        summary_list.append({
            'ticker': ticker,
            'company_name': info.get('company_name', ''),
            'sector': info.get('sector', ''),
            'industry': info.get('industry', ''),
            'sector_category': info.get('sector_category', ''),
            'market_cap_billion': info.get('market_cap_billion', 0),
            'employees': info.get('employees', 0),
            'company_size': info.get('company_size', ''),
            'estimated_market': info.get('estimated_market', ''),
            'country': info.get('country', ''),
            'website': info.get('website', '')
        })
    
    return pd.DataFrame(summary_list)


def create_dividend_summary(dividend_analysis_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """配当分析のサマリーを作成"""
    summary_list = []
    
    for ticker, analysis in dividend_analysis_dict.items():
        summary_list.append({
            'ticker': ticker,
            'has_dividends': analysis.get('has_dividends', False),
            'total_dividends': analysis.get('total_dividends', 0),
            'dividend_yield': analysis.get('dividend_yield', 0),
            'dividend_frequency': analysis.get('dividend_frequency', 'なし'),
            'dividend_growth_rate': analysis.get('dividend_growth_rate', 0),
            'dividend_consistency': analysis.get('dividend_consistency', 0),
            'dividend_count': analysis.get('dividend_count', 0),
            'average_dividend': analysis.get('average_dividend', 0)
        })
    
    return pd.DataFrame(summary_list)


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


def main(ticker_list: Optional[List[Union[int, str]]] = None) -> Tuple[Dict[str, Any], List[str]]:
    """メイン処理"""
    print("=== 企業基本情報・配当データ取得開始 ===")
    
    # JPXマスターデータのダウンロードと読み込み
    jpx_downloader = JPXDataDownloader()
    master_data_path = jpx_downloader.download_master_data()
    df_master = pd.read_excel(master_data_path)
    
    if ticker_list is None:
        # ticker_list.csvから銘柄コードを読み込み（ない場合はdata_j.xlsから取得）
        ticker_list = load_ticker_list()
    
    # 企業基本情報・配当データの取得
    data_dict = fetch_company_dividend_data(ticker_list)
    
    # データの処理と保存
    saved_files = process_and_save_company_dividend_data(data_dict)
    
    print(f"\n=== 処理完了 ===")
    print(f"保存されたファイル数: {len(saved_files)}")
    print("保存されたファイル:")
    for file_path in saved_files:
        print(f"  - {file_path}")
    
    # サマリーの表示
    company_summary = create_company_summary(data_dict['company_info'])
    dividend_summary = create_dividend_summary(data_dict['dividend_analysis'])
    
    print("\n=== 企業基本情報サマリー ===")
    print(company_summary.head())
    
    print("\n=== 配当分析サマリー ===")
    print(dividend_summary.head())
    
    return data_dict, saved_files


if __name__ == "__main__":
    data_dict, saved_files = main()
