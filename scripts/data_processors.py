"""
データ処理機能
取得したデータを加工・分析するためのモジュール
"""

import pandas as pd
import numpy as np
import datetime
import os
from typing import List, Tuple, Optional, Union, Dict, Any


class StockDataProcessor:
    """株価データの処理"""
    
    def __init__(self):
        pass
    
    def process_stock_data(self, data: List[pd.DataFrame], df_master: pd.DataFrame) -> pd.DataFrame:
        """株価データを処理してデータフレームに変換"""
        df = pd.concat(data)
        df = df.reset_index()
        df['Date'] = pd.to_datetime(df['Date']).dt.strftime("%Y-%m-%d")
        df['Date'] = pd.to_datetime(df['Date'])
        
        # 銘柄名をマージ（既に銘柄名がある場合はスキップ）
        if '銘柄名' not in df.columns:
            df = pd.merge(df, df_master[['コード', '銘柄名']], how='left', left_on='ticker', right_on='コード')
            del df['コード']
        
        return df
    
    def create_pivot_table(self, df: pd.DataFrame) -> pd.DataFrame:
        """ピボットテーブルを作成して美しく整形"""
        df_pivot = df.pivot(index='Date', columns='銘柄名', values='Open').reset_index()
        return df_pivot
    


class FinancialDataProcessor:
    """財務データの処理"""
    
    def __init__(self):
        pass
    
    def process_financials(self, financial_data: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
        """財務諸表データを処理"""
        processed = {}
        
        # 損益計算書
        if not financial_data['financials'].empty:
            processed['income_statement'] = financial_data['financials'].T
        
        # 貸借対照表
        if not financial_data['balance_sheet'].empty:
            processed['balance_sheet'] = financial_data['balance_sheet'].T
        
        # キャッシュフロー計算書
        if not financial_data['cashflow'].empty:
            processed['cashflow'] = financial_data['cashflow'].T
        
        # 配当データ
        if not financial_data['dividends'].empty:
            processed['dividends'] = financial_data['dividends'].to_frame('dividend')
        
        return processed
    
    def calculate_financial_ratios(self, financial_data: Dict[str, Any]) -> Dict[str, float]:
        """財務比率を計算"""
        ratios = {}
        info = financial_data['info']
        
        # 基本財務比率
        ratios['pe_ratio'] = info.get('trailingPE', 0)
        ratios['forward_pe'] = info.get('forwardPE', 0)
        ratios['peg_ratio'] = info.get('pegRatio', 0)
        ratios['price_to_book'] = info.get('priceToBook', 0)
        ratios['price_to_sales'] = info.get('priceToSalesTrailing12Months', 0)
        ratios['price_to_cash_flow'] = info.get('priceToCashflow', 0)
        ratios['enterprise_to_revenue'] = info.get('enterpriseToRevenue', 0)
        ratios['enterprise_to_ebitda'] = info.get('enterpriseToEbitda', 0)
        
        # 収益性指標
        ratios['gross_margin'] = info.get('grossMargins', 0)
        ratios['operating_margin'] = info.get('operatingMargins', 0)
        ratios['profit_margin'] = info.get('profitMargins', 0)
        ratios['return_on_assets'] = info.get('returnOnAssets', 0)
        ratios['return_on_equity'] = info.get('returnOnEquity', 0)
        
        # 流動性指標
        ratios['current_ratio'] = info.get('currentRatio', 0)
        ratios['quick_ratio'] = info.get('quickRatio', 0)
        
        # レバレッジ指標
        ratios['debt_to_equity'] = info.get('debtToEquity', 0)
        ratios['debt_to_assets'] = info.get('debtToAssets', 0)
        
        # 成長性指標
        ratios['revenue_growth'] = info.get('revenueGrowth', 0)
        ratios['earnings_growth'] = info.get('earningsGrowth', 0)
        
        return ratios
    


class DataExporter:
    """データのエクスポート機能"""
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        self.subdirs = {
            'stock_data': 'stock_data',
            'financial_data': 'financial_data',
            'company_info': 'company_info',
            'dividend_data': 'dividend_data',
            'analyst_data': 'analyst_data',
            'technical_data': 'technical_data',
            'news_data': 'news_data',
            'summary': 'summary'
        }
        
        # メインディレクトリとサマリーディレクトリを作成
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(os.path.join(output_dir, 'summary'), exist_ok=True)
    
    def _create_ticker_directory(self, ticker: Union[int, str]) -> str:
        """銘柄コード用のディレクトリを作成"""
        ticker_dir = os.path.join(self.output_dir, str(ticker))
        os.makedirs(ticker_dir, exist_ok=True)
        
        # 各サブディレクトリを作成
        for subdir in self.subdirs.values():
            os.makedirs(os.path.join(ticker_dir, subdir), exist_ok=True)
        
        return ticker_dir
    
    def save_to_csv(self, df: pd.DataFrame, filename: str, data_type: str = 'summary', ticker: Optional[Union[int, str]] = None) -> str:
        """データをCSV形式で保存"""
        if ticker is not None:
            # 銘柄コード別のディレクトリに保存
            ticker_dir = self._create_ticker_directory(ticker)
            subdir = self.subdirs.get(data_type, 'summary')
            file_path = os.path.join(ticker_dir, subdir, f"{filename}.csv")
        else:
            # 従来の方法（全体サマリー用）
            subdir = self.subdirs.get(data_type, 'summary')
            file_path = os.path.join(self.output_dir, subdir, f"{filename}.csv")
        
        df.to_csv(file_path, index=False, encoding='utf-8-sig')
        print(f"データを保存しました: {file_path}")
        return file_path
    
    def save_multiple_csvs(self, data_dict: Dict[str, pd.DataFrame], prefix: str = "data", data_type: str = 'summary', ticker: Optional[Union[int, str]] = None) -> List[str]:
        """複数のデータをCSV形式で保存"""
        saved_files = []
        
        if ticker is not None:
            # 銘柄コード別のディレクトリに保存
            ticker_dir = self._create_ticker_directory(ticker)
            subdir = self.subdirs.get(data_type, 'summary')
            
            for name, df in data_dict.items():
                if not df.empty:
                    file_path = os.path.join(ticker_dir, subdir, f"{prefix}_{name}.csv")
                    df.to_csv(file_path, index=False, encoding='utf-8-sig')
                    saved_files.append(file_path)
                    print(f"データを保存しました: {file_path}")
        else:
            # 従来の方法（全体サマリー用）
            subdir = self.subdirs.get(data_type, 'summary')
            
            for name, df in data_dict.items():
                if not df.empty:
                    file_path = os.path.join(self.output_dir, subdir, f"{prefix}_{name}.csv")
                    df.to_csv(file_path, index=False, encoding='utf-8-sig')
                    saved_files.append(file_path)
                    print(f"データを保存しました: {file_path}")
        
        return saved_files
    
    def save_financial_ratios(self, ratios: Dict[str, float], ticker: Union[int, str]) -> str:
        """財務比率をCSV形式で保存"""
        ticker_dir = self._create_ticker_directory(ticker)
        subdir = self.subdirs['financial_data']
        file_path = os.path.join(ticker_dir, subdir, f"financial_ratios.csv")
        
        df = pd.DataFrame(list(ratios.items()), columns=['ratio', 'value'])
        df['ticker'] = ticker
        df.to_csv(file_path, index=False, encoding='utf-8-sig')
        print(f"財務比率を保存しました: {file_path}")
        return file_path
