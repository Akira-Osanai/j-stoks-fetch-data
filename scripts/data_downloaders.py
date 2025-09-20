"""
データダウンロード機能
各種金融データを取得するためのモジュール
"""

import pandas as pd
import numpy as np
import datetime
import os
import urllib.request
import re
from typing import List, Tuple, Optional, Union, Dict, Any
from curl_cffi import requests
import yfinance as yf


class JPXDataDownloader:
    """JPX（日本取引所グループ）からのデータダウンロード"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
    
    def download_master_data(self) -> str:
        """上場企業マスターデータをダウンロード"""
        base_url = "https://www.jpx.co.jp"
        stats_url = f"{base_url}/markets/statistics-equities/misc/01.html"
        
        # 既存ファイルのパス
        existing_file = os.path.join(self.data_dir, "data_j.xls")
        
        # 今日すでにダウンロード済みかチェック
        if os.path.exists(existing_file):
            file_time = datetime.datetime.fromtimestamp(os.path.getmtime(existing_file))
            today = datetime.datetime.now().date()
            if file_time.date() == today:
                print(f"今日すでにダウンロード済み: {existing_file}")
                return existing_file
        
        print("JPXサイトから上場企業マスターデータをダウンロード中...")
        
        try:
            # ページのHTMLを取得
            with urllib.request.urlopen(stats_url) as response:
                html_content = response.read().decode('utf-8')
            
            # Excelファイルのリンクを検索
            excel_patterns = [
                r'href="([^"]*data_j[^"]*\.xls[^"]*)"',
                r'href="([^"]*上場会社一覧[^"]*\.xls[^"]*)"',
                r'href="([^"]*\.xls[^"]*)"'
            ]
            
            excel_url = None
            for pattern in excel_patterns:
                matches = re.findall(pattern, html_content)
                if matches:
                    excel_url = matches[0]
                    break
            
            if not excel_url:
                raise Exception("上場企業マスターデータのExcelファイルが見つかりません")
            
            # 相対URLの場合は絶対URLに変換
            if excel_url.startswith('/'):
                excel_url = base_url + excel_url
            elif not excel_url.startswith('http'):
                excel_url = base_url + '/' + excel_url
            
            print(f"ダウンロードURL: {excel_url}")
            
            # ファイルをダウンロード
            download_path = os.path.join(self.data_dir, "data_j.xls")
            urllib.request.urlretrieve(excel_url, download_path)
            
            print(f"ダウンロード完了: {download_path}")
            return download_path
            
        except Exception as e:
            print(f"ダウンロードエラー: {e}")
            # 既存のファイルがある場合はそれを使用
            if os.path.exists(existing_file):
                print(f"既存のファイルを使用: {existing_file}")
                return existing_file
            else:
                raise Exception(f"ダウンロードに失敗し、既存のファイルも見つかりません: {e}")


class YahooFinanceDownloader:
    """Yahoo Financeからのデータダウンロード"""
    
    def __init__(self, output_dir: str = "output"):
        # Chromeセッションを作成してフィンガープリント対策
        self.session = requests.Session(impersonate="chrome")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def _is_file_updated_today(self, file_path: str) -> bool:
        """ファイルが今日更新されているかチェック"""
        if not os.path.exists(file_path):
            return False
        
        file_time = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))
        today = datetime.datetime.now().date()
        return file_time.date() == today
    
    def get_last_date_from_csv(self, file_path: str, date_column: str = 'Date') -> Optional[datetime.datetime]:
        """CSVファイルから最後の日付を取得"""
        if not os.path.exists(file_path):
            return None
        
        try:
            df = pd.read_csv(file_path)
            if df.empty or date_column not in df.columns:
                return None
            
            df[date_column] = pd.to_datetime(df[date_column])
            return df[date_column].max()
        except Exception as e:
            print(f"  ⚠️ {file_path} の最後の日付取得に失敗: {e}")
            return None
    
    def get_stock_data_for_period(self, ticker: Union[int, str], start_date: datetime.datetime, end_date: datetime.datetime) -> pd.DataFrame:
        """指定期間の株価データを取得"""
        try:
            symbol = str(ticker) + '.T'
            ticker_obj = yf.Ticker(symbol, session=self.session)
            
            # 期間を指定してデータを取得
            hist = ticker_obj.history(start=start_date, end=end_date)
            
            if hist.empty:
                return pd.DataFrame()
            
            hist['ticker'] = ticker
            hist = hist.reset_index()
            hist['Date'] = pd.to_datetime(hist['Date']).dt.tz_localize(None)
            
            return hist
            
        except Exception as e:
            if "404" in str(e) or "Not Found" in str(e):
                print(f"  ⚠️ {ticker} の期間指定データが見つかりませんでした（銘柄が存在しない可能性があります）")
            else:
                print(f"  ✗ {ticker} の期間指定データ取得に失敗: {e}")
            return pd.DataFrame()
    
    def get_stock_data(self, ticker_list: List[Union[int, str]]) -> List[pd.DataFrame]:
        """株価データを取得（ヒストリカルデータ）"""
        data: List[pd.DataFrame] = []
        
        # 証券コードをYahoo Finance形式に変換
        symbols_list = [str(ticker) + '.T' for ticker in ticker_list]
        
        # 複数銘柄を一括取得
        tickers_data = yf.Tickers(symbols_list, session=self.session)
        
        for i, ticker in enumerate(ticker_list):
            try:
                symbol = symbols_list[i]
                history = tickers_data.tickers[symbol].history(period="max")
                
                # データが空の場合は404エラーの可能性
                if history.empty:
                    print(f"  ⚠️ {ticker} のデータが取得できませんでした（銘柄が存在しない可能性があります）")
                    continue
                
                history['ticker'] = ticker
                data.append(history)
                
            except Exception as e:
                # 404エラーやその他のエラーをハンドリング
                if "404" in str(e) or "Not Found" in str(e):
                    print(f"  ⚠️ {ticker} のデータが見つかりませんでした（銘柄が存在しない可能性があります）")
                else:
                    print(f"  ✗ {ticker} のデータ取得に失敗: {e}")
                continue
        
        return data
    
    def get_stock_data_incremental(self, ticker: Union[int, str]) -> pd.DataFrame:
        """増分で株価データを取得"""
        cache_file = os.path.join(self.output_dir, str(ticker), "stock_data", "stock_data.csv")
        last_date = self.get_last_date_from_csv(cache_file, 'Date')
        
        if last_date:
            print(f"  📅 {ticker} の最後のデータ日付: {last_date.strftime('%Y-%m-%d')}")
            
            # 既存データの読み込み
            try:
                existing_df = pd.read_csv(cache_file)
                existing_df['Date'] = pd.to_datetime(existing_df['Date']).dt.tz_localize(None)
                
                # 新しいデータを取得（最後の日付の翌日から）
                start_date = last_date + datetime.timedelta(days=1)
                end_date = datetime.datetime.now()
                
                print(f"  🔄 {ticker} の増分データを取得中: {start_date.strftime('%Y-%m-%d')} ～ {end_date.strftime('%Y-%m-%d')}")
                new_data = self.get_stock_data_for_period(ticker, start_date, end_date)
                
                if not new_data.empty:
                    print(f"  ✅ {ticker} の新規データ {len(new_data)} 件を取得")
                    # 新しいデータのタイムゾーンを統一
                    new_data['Date'] = pd.to_datetime(new_data['Date']).dt.tz_localize(None)
                    # 既存データと新規データをマージ
                    combined_df = pd.concat([existing_df, new_data], ignore_index=True)
                    # 重複を除去（日付でソート）
                    combined_df = combined_df.drop_duplicates(subset=['Date']).sort_values('Date')
                    return combined_df
                else:
                    print(f"  ℹ️ {ticker} の新規データはありません")
                    return existing_df
                    
            except Exception as e:
                print(f"  ⚠️ {ticker} の既存データ読み込みに失敗: {e}")
                # 既存データが読み込めない場合は全期間取得
                return self.get_stock_data([ticker])[0]
        else:
            print(f"  🆕 {ticker} の初回データを取得中")
            # 初回取得
            return self.get_stock_data([ticker])[0]
    
    def get_financial_data(self, ticker: Union[int, str]) -> Dict[str, Any]:
        """財務諸表データを取得"""
        # キャッシュファイルのパス
        cache_file = os.path.join(self.output_dir, str(ticker), "financial_data", "financial_ratios.csv")
        
        # 今日すでに取得済みかチェック
        if self._is_file_updated_today(cache_file):
            print(f"  📁 {ticker} の財務データは今日すでに取得済みです")
            try:
                # 簡略化されたキャッシュデータを返す
                return {
                    'ticker': ticker,
                    'info': {},
                    'financials': pd.DataFrame(),
                    'balance_sheet': pd.DataFrame(),
                    'cashflow': pd.DataFrame(),
                    'earnings': pd.DataFrame(),
                    'recommendations': pd.DataFrame(),
                    'dividends': pd.DataFrame(),
                    'splits': pd.DataFrame(),
                    'actions': pd.DataFrame(),
                    'institutional_holders': pd.DataFrame(),
                    'major_holders': pd.DataFrame(),
                    'calendar': pd.DataFrame(),
                    'isin': '',
                    'options': []
                }
            except:
                pass  # ファイルが破損している場合は再取得
        
        symbol = str(ticker) + '.T'
        ticker_obj = yf.Ticker(symbol, session=self.session)
        
        # earnings APIは非推奨のため、income_stmtから代替データを取得
        try:
            income_stmt = ticker_obj.income_stmt
            earnings = income_stmt if not income_stmt.empty else pd.DataFrame()
        except:
            earnings = pd.DataFrame()
        
        financial_data = {
            'ticker': ticker,
            'info': ticker_obj.info,
            'financials': ticker_obj.financials,
            'balance_sheet': ticker_obj.balance_sheet,
            'cashflow': ticker_obj.cashflow,
            'earnings': earnings,  # 非推奨APIの代わりにincome_stmtを使用
            'recommendations': ticker_obj.recommendations,
            'dividends': ticker_obj.dividends,
            'splits': ticker_obj.splits,
            'actions': ticker_obj.actions,
            'institutional_holders': ticker_obj.institutional_holders,
            'major_holders': ticker_obj.major_holders,
            'calendar': ticker_obj.calendar,
            'isin': ticker_obj.isin,
            'options': ticker_obj.options
        }
        
        return financial_data
    
    def get_company_info(self, ticker: Union[int, str]) -> Dict[str, Any]:
        """企業基本情報を取得"""
        # キャッシュファイルのパス
        cache_file = os.path.join(self.output_dir, str(ticker), "company_info", "company_info.csv")
        
        # 今日すでに取得済みかチェック
        if self._is_file_updated_today(cache_file):
            print(f"  📁 {ticker} の企業基本情報は今日すでに取得済みです")
            try:
                df = pd.read_csv(cache_file)
                return df.iloc[0].to_dict()
            except:
                pass  # ファイルが破損している場合は再取得
        
        try:
            symbol = str(ticker) + '.T'
            ticker_obj = yf.Ticker(symbol, session=self.session)
            
            info = ticker_obj.info
            if not info or len(info) == 0:
                print(f"  ⚠️ {ticker} の企業基本情報が取得できませんでした（銘柄が存在しない可能性があります）")
                return {
                    'ticker': ticker,
                    'symbol': symbol,
                    'company_name': '',
                    'sector': '',
                    'industry': '',
                    'market_cap': 0,
                    'employees': 0,
                    'website': '',
                    'description': '',
                    'country': '',
                    'city': '',
                    'state': '',
                    'zip': '',
                    'phone': '',
                    'ceo': '',
                    'exchange': '',
                    'currency': '',
                    'timezone': '',
                    'quote_type': '',
                    'shares_outstanding': 0,
                    'float_shares': 0,
                    'implied_shares_outstanding': 0
                }
            
            return {
                'ticker': ticker,
                'symbol': symbol,
                'company_name': info.get('longName', ''),
                'sector': info.get('sector', ''),
                'industry': info.get('industry', ''),
                'market_cap': info.get('marketCap', 0),
                'employees': info.get('fullTimeEmployees', 0),
                'website': info.get('website', ''),
                'description': info.get('longBusinessSummary', ''),
                'country': info.get('country', ''),
                'city': info.get('city', ''),
                'state': info.get('state', ''),
                'zip': info.get('zip', ''),
                'phone': info.get('phone', ''),
                'ceo': info.get('ceo', ''),
                'exchange': info.get('exchange', ''),
                'currency': info.get('currency', ''),
                'timezone': info.get('timezone', ''),
                'quote_type': info.get('quoteType', ''),
                'shares_outstanding': info.get('sharesOutstanding', 0),
                'float_shares': info.get('floatShares', 0),
                'implied_shares_outstanding': info.get('impliedSharesOutstanding', 0)
            }
            
        except Exception as e:
            if "404" in str(e) or "Not Found" in str(e):
                print(f"  ⚠️ {ticker} の企業基本情報が見つかりませんでした（銘柄が存在しない可能性があります）")
            else:
                print(f"  ✗ {ticker} の企業基本情報取得に失敗: {e}")
            return {
                'ticker': ticker,
                'symbol': str(ticker) + '.T',
                'company_name': '',
                'sector': '',
                'industry': '',
                'market_cap': 0,
                'employees': 0,
                'website': '',
                'description': '',
                'country': '',
                'city': '',
                'state': '',
                'zip': '',
                'phone': '',
                'ceo': '',
                'exchange': '',
                'currency': '',
                'timezone': '',
                'quote_type': '',
                'shares_outstanding': 0,
                'float_shares': 0,
                'implied_shares_outstanding': 0
            }
    
    def get_dividend_data(self, ticker: Union[int, str]) -> pd.DataFrame:
        """配当データを取得"""
        # キャッシュファイルのパス
        cache_file = os.path.join(self.output_dir, str(ticker), "dividend_data", "dividend_data.csv")
        
        # 今日すでに取得済みかチェック
        if self._is_file_updated_today(cache_file):
            print(f"  📁 {ticker} の配当データは今日すでに取得済みです")
            try:
                df = pd.read_csv(cache_file)
                df['date'] = pd.to_datetime(df['date'])
                return df
            except:
                pass  # ファイルが破損している場合は再取得
        
        try:
            symbol = str(ticker) + '.T'
            ticker_obj = yf.Ticker(symbol, session=self.session)
            
            dividends = ticker_obj.dividends
            splits = ticker_obj.splits
            actions = ticker_obj.actions
            
            # データが空の場合は404エラーの可能性
            if dividends.empty and splits.empty and actions.empty:
                print(f"  ⚠️ {ticker} の配当データが取得できませんでした（銘柄が存在しない可能性があります）")
                return pd.DataFrame()
            
            # 配当データをDataFrameに変換
            dividend_data = []
            for date, amount in dividends.items():
                dividend_data.append({
                    'date': date,
                    'dividend': amount,
                    'ticker': ticker
                })
            
            return pd.DataFrame(dividend_data)
            
        except Exception as e:
            if "404" in str(e) or "Not Found" in str(e):
                print(f"  ⚠️ {ticker} の配当データが見つかりませんでした（銘柄が存在しない可能性があります）")
            else:
                print(f"  ✗ {ticker} の配当データ取得に失敗: {e}")
            return pd.DataFrame()
    
    def get_analyst_data(self, ticker: Union[int, str]) -> Dict[str, Any]:
        """アナリスト予測データを取得"""
        # キャッシュファイルのパス
        cache_file = os.path.join(self.output_dir, str(ticker), "analyst_data", "recommendations.csv")
        
        # 今日すでに取得済みかチェック
        if self._is_file_updated_today(cache_file):
            print(f"  📁 {ticker} のアナリストデータは今日すでに取得済みです")
            try:
                recommendations_df = pd.read_csv(cache_file)
                return {
                    'ticker': ticker,
                    'recommendations': recommendations_df,
                    'earnings': pd.DataFrame()  # 簡略化
                }
            except:
                pass  # ファイルが破損している場合は再取得
        
        try:
            symbol = str(ticker) + '.T'
            ticker_obj = yf.Ticker(symbol, session=self.session)
            
            recommendations = ticker_obj.recommendations
            # earnings APIは非推奨のため、income_stmtから代替データを取得
            try:
                income_stmt = ticker_obj.income_stmt
                earnings = income_stmt if not income_stmt.empty else pd.DataFrame()
            except:
                earnings = pd.DataFrame()
            
            # データが空の場合は404エラーの可能性
            if recommendations.empty and earnings.empty:
                print(f"  ⚠️ {ticker} のアナリストデータが取得できませんでした（銘柄が存在しない可能性があります）")
                return {
                    'ticker': ticker,
                    'recommendations': pd.DataFrame(),
                    'earnings': pd.DataFrame()
                }
            
            return {
                'ticker': ticker,
                'recommendations': recommendations,
                'earnings': earnings
            }
            
        except Exception as e:
            if "404" in str(e) or "Not Found" in str(e):
                print(f"  ⚠️ {ticker} のアナリストデータが見つかりませんでした（銘柄が存在しない可能性があります）")
            else:
                print(f"  ✗ {ticker} のアナリストデータ取得に失敗: {e}")
            return {
                'ticker': ticker,
                'recommendations': pd.DataFrame(),
                'earnings': pd.DataFrame()
            }
    
    def get_holders_data(self, ticker: Union[int, str]) -> Dict[str, pd.DataFrame]:
        """株主データを取得"""
        symbol = str(ticker) + '.T'
        ticker_obj = yf.Ticker(symbol, session=self.session)
        
        return {
            'ticker': ticker,
            'institutional_holders': ticker_obj.institutional_holders,
            'major_holders': ticker_obj.major_holders
        }
    
    def get_news_data(self, ticker: Union[int, str]) -> List[Dict[str, Any]]:
        """ニュースデータを取得"""
        try:
            symbol = str(ticker) + '.T'
            ticker_obj = yf.Ticker(symbol, session=self.session)
            
            news = ticker_obj.news
            if not news:
                print(f"  ⚠️ {ticker} のニュースデータが取得できませんでした（銘柄が存在しない可能性があります）")
                return []
            
            return news
            
        except Exception as e:
            if "404" in str(e) or "Not Found" in str(e):
                print(f"  ⚠️ {ticker} のニュースデータが見つかりませんでした（銘柄が存在しない可能性があります）")
            else:
                print(f"  ✗ {ticker} のニュースデータ取得に失敗: {e}")
            return []
    
    def get_news_data_incremental(self, ticker: Union[int, str]) -> List[Dict[str, Any]]:
        """増分でニュースデータを取得"""
        cache_file = os.path.join(self.output_dir, str(ticker), "news_data", "news_data.csv")
        last_timestamp = self.get_last_timestamp_from_news_csv(cache_file)
        
        if last_timestamp:
            print(f"  📅 {ticker} の最後のニュース日時: {datetime.datetime.fromtimestamp(last_timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 既存データの読み込み
            try:
                existing_df = pd.read_csv(cache_file)
                existing_news = existing_df.to_dict('records')
                
                # 新しいニュースデータを取得
                new_news = self.get_news_data(ticker)
                
                if new_news:
                    # 既存データと新規データをマージ（重複除去）
                    combined_news = self.merge_news_data(existing_news, new_news, last_timestamp)
                    print(f"  ✅ {ticker} の新規ニュース {len(combined_news) - len(existing_news)} 件を取得")
                    return combined_news
                else:
                    print(f"  ℹ️ {ticker} の新規ニュースはありません")
                    return existing_news
                    
            except Exception as e:
                print(f"  ⚠️ {ticker} の既存ニュースデータ読み込みに失敗: {e}")
                # 既存データが読み込めない場合は全期間取得
                return self.get_news_data(ticker)
        else:
            print(f"  🆕 {ticker} の初回ニュースデータを取得中")
            # 初回取得
            return self.get_news_data(ticker)
    
    def get_last_timestamp_from_news_csv(self, file_path: str) -> Optional[float]:
        """ニュースCSVファイルから最後のタイムスタンプを取得"""
        if not os.path.exists(file_path):
            return None
        
        try:
            df = pd.read_csv(file_path)
            if df.empty or 'providerPublishTime' not in df.columns:
                return None
            
            return df['providerPublishTime'].max()
        except Exception as e:
            print(f"  ⚠️ {file_path} の最後のタイムスタンプ取得に失敗: {e}")
            return None
    
    def merge_news_data(self, existing_news: List[Dict[str, Any]], new_news: List[Dict[str, Any]], last_timestamp: float) -> List[Dict[str, Any]]:
        """ニュースデータをマージ（重複除去）"""
        # 既存のニュースIDを取得
        existing_ids = {news.get('uuid', '') for news in existing_news if 'uuid' in news}
        
        # 新しいニュースのみをフィルタリング
        filtered_new_news = []
        for news in new_news:
            if news.get('uuid', '') not in existing_ids:
                # タイムスタンプが最後のタイムスタンプより新しいもののみ
                if news.get('providerPublishTime', 0) > last_timestamp:
                    filtered_new_news.append(news)
        
        # 既存データと新規データをマージ
        return existing_news + filtered_new_news
    
    def get_technical_indicators(self, ticker: Union[int, str], period: str = "1y") -> pd.DataFrame:
        """テクニカル指標用の株価データを取得（計算は別モジュールで実行）"""
        try:
            symbol = str(ticker) + '.T'
            ticker_obj = yf.Ticker(symbol, session=self.session)
            
            # 株価データを取得
            hist = ticker_obj.history(period=period)
            
            if hist.empty:
                print(f"  ⚠️ {ticker} の株価データが取得できませんでした（銘柄が存在しない可能性があります）")
                return pd.DataFrame()
            
            hist['ticker'] = ticker
            return hist
            
        except Exception as e:
            if "404" in str(e) or "Not Found" in str(e):
                print(f"  ⚠️ {ticker} の株価データが見つかりませんでした（銘柄が存在しない可能性があります）")
            else:
                print(f"  ✗ {ticker} の株価データ取得に失敗: {e}")
            return pd.DataFrame()
    
    def get_technical_indicators_incremental(self, ticker: Union[int, str]) -> pd.DataFrame:
        """増分でテクニカル指標用の株価データを取得"""
        # テクニカル指標は株価データに基づいて計算されるため、
        # 株価データの増分取得を使用
        return self.get_stock_data_incremental(ticker)
