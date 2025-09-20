"""
アナリスト予測データ取得専用スクリプト
Yahoo Financeからアナリスト予測・推奨・業績予想データを取得・分析します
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


class AnalystDataProcessor:
    """アナリスト予測データの処理・分析"""
    
    def __init__(self):
        pass
    
    def process_recommendations(self, recommendations: pd.DataFrame, ticker: Union[int, str]) -> Dict[str, Any]:
        """アナリスト推奨データを処理"""
        if recommendations.empty:
            return {
                'ticker': ticker,
                'has_recommendations': False,
                'total_recommendations': 0,
                'latest_recommendation': None,
                'recommendation_trend': 'なし',
                'strong_buy_ratio': 0,
                'buy_ratio': 0,
                'hold_ratio': 0,
                'sell_ratio': 0,
                'strong_sell_ratio': 0
            }
        
        # 推奨の集計（Yahoo Financeの実際の構造に合わせて修正）
        total_recommendations = recommendations['strongBuy'].sum() + recommendations['buy'].sum() + recommendations['hold'].sum() + recommendations['sell'].sum() + recommendations['strongSell'].sum()
        
        if total_recommendations == 0:
            return {
                'ticker': ticker,
                'has_recommendations': False,
                'total_recommendations': 0,
                'latest_recommendation': None,
                'recommendation_trend': 'なし',
                'strong_buy_ratio': 0,
                'buy_ratio': 0,
                'hold_ratio': 0,
                'sell_ratio': 0,
                'strong_sell_ratio': 0
            }
        
        # 各推奨の割合を計算
        strong_buy_ratio = (recommendations['strongBuy'].sum() / total_recommendations) * 100
        buy_ratio = (recommendations['buy'].sum() / total_recommendations) * 100
        hold_ratio = (recommendations['hold'].sum() / total_recommendations) * 100
        sell_ratio = (recommendations['sell'].sum() / total_recommendations) * 100
        strong_sell_ratio = (recommendations['strongSell'].sum() / total_recommendations) * 100
        
        # 最新の推奨（最も多い推奨を選択）
        latest_period = recommendations.iloc[-1] if not recommendations.empty else None
        if latest_period is not None:
            latest_recommendation = self._get_dominant_recommendation(latest_period)
        else:
            latest_recommendation = None
        
        # 推奨の傾向分析
        recommendation_trend = self._analyze_recommendation_trend(recommendations)
        
        return {
            'ticker': ticker,
            'has_recommendations': True,
            'total_recommendations': total_recommendations,
            'latest_recommendation': latest_recommendation,
            'recommendation_trend': recommendation_trend,
            'strong_buy_ratio': strong_buy_ratio,
            'buy_ratio': buy_ratio,
            'hold_ratio': hold_ratio,
            'sell_ratio': sell_ratio,
            'strong_sell_ratio': strong_sell_ratio,
            'average_rating': self._calculate_average_rating_from_counts(strong_buy_ratio, buy_ratio, hold_ratio, sell_ratio, strong_sell_ratio)
        }
    
    def process_earnings_forecasts(self, earnings: pd.DataFrame, ticker: Union[int, str]) -> Dict[str, Any]:
        """業績予想データを処理"""
        if earnings is None or earnings.empty:
            return {
                'ticker': ticker,
                'has_earnings_forecasts': False,
                'current_quarter_eps': None,
                'next_quarter_eps': None,
                'current_year_eps': None,
                'next_year_eps': None,
                'eps_growth_rate': 0,
                'revenue_growth_rate': 0
            }
        
        # Yahoo Financeのearnings APIは非推奨のため、代替データを使用
        # 実際の実装では財務諸表データから予想を推定する必要がある
        return {
            'ticker': ticker,
            'has_earnings_forecasts': False,  # Yahoo Financeでは直接取得不可
            'current_quarter_eps': None,
            'next_quarter_eps': None,
            'current_year_eps': None,
            'next_year_eps': None,
            'eps_growth_rate': 0,
            'forecast_accuracy': 0
        }
    
    def _get_dominant_recommendation(self, period_data: pd.Series) -> str:
        """期間内で最も多い推奨を取得"""
        recommendations = {
            'Strong Buy': period_data.get('strongBuy', 0),
            'Buy': period_data.get('buy', 0),
            'Hold': period_data.get('hold', 0),
            'Sell': period_data.get('sell', 0),
            'Strong Sell': period_data.get('strongSell', 0)
        }
        return max(recommendations, key=recommendations.get)
    
    def _analyze_recommendation_trend(self, recommendations: pd.DataFrame) -> str:
        """推奨の傾向を分析"""
        if len(recommendations) < 2:
            return 'データ不足'
        
        # 時系列で推奨の変化を分析
        recent_recommendations = recommendations.tail(2)  # 最近2期間
        older_recommendations = recommendations.head(2)   # 古い2期間
        
        recent_avg = self._calculate_average_rating_from_dataframe(recent_recommendations)
        older_avg = self._calculate_average_rating_from_dataframe(older_recommendations)
        
        if recent_avg > older_avg + 0.5:
            return '改善傾向'
        elif recent_avg < older_avg - 0.5:
            return '悪化傾向'
        else:
            return '横ばい'
    
    def _calculate_average_rating_from_dataframe(self, recommendations: pd.DataFrame) -> float:
        """DataFrameから推奨の平均スコアを計算"""
        if recommendations.empty:
            return 0
        
        total_score = 0
        total_count = 0
        
        for _, row in recommendations.iterrows():
            strong_buy = row.get('strongBuy', 0)
            buy = row.get('buy', 0)
            hold = row.get('hold', 0)
            sell = row.get('sell', 0)
            strong_sell = row.get('strongSell', 0)
            
            period_total = strong_buy + buy + hold + sell + strong_sell
            if period_total > 0:
                period_score = (strong_buy * 5 + buy * 4 + hold * 3 + sell * 2 + strong_sell * 1)
                total_score += period_score
                total_count += period_total
        
        return total_score / total_count if total_count > 0 else 0
    
    def _calculate_average_rating_from_counts(self, strong_buy_ratio: float, buy_ratio: float, hold_ratio: float, sell_ratio: float, strong_sell_ratio: float) -> float:
        """割合から推奨の平均スコアを計算"""
        return (strong_buy_ratio * 5 + buy_ratio * 4 + hold_ratio * 3 + sell_ratio * 2 + strong_sell_ratio * 1) / 100
    
    def _calculate_eps_growth_rate(self, current_year_eps: float, next_year_eps: float) -> float:
        """EPS成長率を計算"""
        if current_year_eps and next_year_eps and current_year_eps != 0:
            return ((next_year_eps - current_year_eps) / abs(current_year_eps)) * 100
        return 0.0
    
    def _calculate_forecast_accuracy(self, earnings: pd.DataFrame) -> float:
        """予想精度を計算（簡易版）"""
        # 実際の実装では過去の予想と実績を比較する必要がある
        # ここでは簡易的にデータの一貫性をチェック
        if len(earnings) < 2:
            return 0.0
        
        # 予想値の変動係数を計算
        numeric_columns = earnings.select_dtypes(include=[np.number]).columns
        if len(numeric_columns) == 0:
            return 0.0
        
        cv_scores = []
        for col in numeric_columns:
            values = earnings[col].dropna()
            if len(values) > 1:
                cv = values.std() / values.mean() if values.mean() != 0 else 0
                cv_scores.append(cv)
        
        # 変動係数の平均（低いほど予想が安定）
        avg_cv = np.mean(cv_scores) if cv_scores else 0
        accuracy = max(0, 100 - (avg_cv * 100))  # 0-100のスコアに変換
        
        return accuracy


class PriceTargetProcessor:
    """価格目標の処理・分析"""
    
    def __init__(self):
        pass
    
    def process_price_targets(self, recommendations: pd.DataFrame, ticker: Union[int, str]) -> Dict[str, Any]:
        """価格目標データを処理（Yahoo Financeでは価格目標データが限定的なため簡易版）"""
        # Yahoo Financeでは価格目標データが直接取得できないため、推奨データから推定
        if recommendations.empty:
            return {
                'ticker': ticker,
                'has_price_targets': False,
                'average_price_target': 0,
                'highest_price_target': 0,
                'lowest_price_target': 0,
                'price_target_upside': 0,
                'price_target_consensus': 'なし'
            }
        
        # 推奨データから価格目標を推定（簡易版）
        # 実際の実装では別のAPIやデータソースを使用する必要がある
        return {
            'ticker': ticker,
            'has_price_targets': False,  # Yahoo Financeでは直接取得不可
            'average_price_target': 0,
            'highest_price_target': 0,
            'lowest_price_target': 0,
            'price_target_upside': 0,
            'price_target_consensus': 'データなし',
            'price_target_count': 0
        }
    
    def _analyze_price_target_consensus(self, price_targets: pd.Series) -> str:
        """価格目標の合意度を分析"""
        if len(price_targets) < 2:
            return 'データ不足'
        
        # 価格目標の分散を計算
        std_dev = price_targets.std()
        mean_price = price_targets.mean()
        cv = std_dev / mean_price if mean_price != 0 else 0
        
        if cv < 0.1:
            return '高い合意'
        elif cv < 0.2:
            return '中程度の合意'
        else:
            return '低い合意'


def fetch_analyst_data(ticker_list: List[Union[int, str]]) -> Dict[str, Any]:
    """複数銘柄のアナリスト予測データを一括取得"""
    yahoo_downloader = YahooFinanceDownloader()
    analyst_processor = AnalystDataProcessor()
    price_target_processor = PriceTargetProcessor()
    
    all_recommendations = {}
    all_earnings_forecasts = {}
    all_recommendation_analysis = {}
    all_earnings_analysis = {}
    all_price_target_analysis = {}
    
    print(f"アナリスト予測データを取得中... {len(ticker_list)}銘柄")
    
    for i, ticker in enumerate(ticker_list):
        print(f"処理中: {ticker} ({i+1}/{len(ticker_list)})")
        
        try:
            # アナリストデータを取得
            analyst_data = yahoo_downloader.get_analyst_data(ticker)
            
            # 推奨データを処理
            recommendations = analyst_data.get('recommendations', pd.DataFrame())
            all_recommendations[ticker] = recommendations
            recommendation_analysis = analyst_processor.process_recommendations(recommendations, ticker)
            all_recommendation_analysis[ticker] = recommendation_analysis
            
            # 業績予想データを処理
            earnings = analyst_data.get('earnings', pd.DataFrame())
            all_earnings_forecasts[ticker] = earnings
            earnings_analysis = analyst_processor.process_earnings_forecasts(earnings, ticker)
            all_earnings_analysis[ticker] = earnings_analysis
            
            # 価格目標データを処理
            price_target_analysis = price_target_processor.process_price_targets(recommendations, ticker)
            all_price_target_analysis[ticker] = price_target_analysis
            
            print(f"  ✓ {ticker} のデータ取得完了")
            
        except Exception as e:
            print(f"  ✗ {ticker} のデータ取得に失敗: {e}")
            continue
    
    return {
        'recommendations': all_recommendations,
        'earnings_forecasts': all_earnings_forecasts,
        'recommendation_analysis': all_recommendation_analysis,
        'earnings_analysis': all_earnings_analysis,
        'price_target_analysis': all_price_target_analysis
    }


def process_and_save_analyst_data(data_dict: Dict[str, Any]) -> List[str]:
    """アナリスト予測データを処理してCSVファイルに保存"""
    data_exporter = DataExporter()
    saved_files = []
    
    # 各銘柄のデータを個別に保存
    for ticker in data_dict['recommendation_analysis'].keys():
        print(f"銘柄 {ticker} のデータを保存中...")
        
        # 推奨データを保存
        if ticker in data_dict['recommendations'] and not data_dict['recommendations'][ticker].empty:
            recommendations = data_dict['recommendations'][ticker].copy()
            recommendations['ticker'] = ticker
            file_path = data_exporter.save_to_csv(recommendations, "recommendations", "analyst_data", ticker)
            saved_files.append(file_path)
        
        # 業績予想データを保存
        if ticker in data_dict['earnings_forecasts'] and data_dict['earnings_forecasts'][ticker] is not None and not data_dict['earnings_forecasts'][ticker].empty:
            earnings = data_dict['earnings_forecasts'][ticker].copy()
            earnings['ticker'] = ticker
            file_path = data_exporter.save_to_csv(earnings, "earnings_forecasts", "analyst_data", ticker)
            saved_files.append(file_path)
        
        # 推奨分析データを保存
        if ticker in data_dict['recommendation_analysis']:
            recommendation_analysis = data_dict['recommendation_analysis'][ticker]
            analysis_df = pd.DataFrame([recommendation_analysis])
            file_path = data_exporter.save_to_csv(analysis_df, "recommendation_analysis", "analyst_data", ticker)
            saved_files.append(file_path)
        
        # 業績分析データを保存
        if ticker in data_dict['earnings_analysis']:
            earnings_analysis = data_dict['earnings_analysis'][ticker]
            analysis_df = pd.DataFrame([earnings_analysis])
            file_path = data_exporter.save_to_csv(analysis_df, "earnings_analysis", "analyst_data", ticker)
            saved_files.append(file_path)
        
        # 価格目標分析データを保存
        if ticker in data_dict['price_target_analysis']:
            price_target_analysis = data_dict['price_target_analysis'][ticker]
            analysis_df = pd.DataFrame([price_target_analysis])
            file_path = data_exporter.save_to_csv(analysis_df, "price_target_analysis", "analyst_data", ticker)
            saved_files.append(file_path)
    
    # 全体サマリーを作成
    recommendation_summary = create_recommendation_summary(data_dict['recommendation_analysis'])
    earnings_summary = create_earnings_summary(data_dict['earnings_analysis'])
    price_target_summary = create_price_target_summary(data_dict['price_target_analysis'])
    
    # サマリーを保存
    recommendation_summary_file = data_exporter.save_to_csv(recommendation_summary, "recommendation_summary", "summary")
    earnings_summary_file = data_exporter.save_to_csv(earnings_summary, "earnings_summary", "summary")
    price_target_summary_file = data_exporter.save_to_csv(price_target_summary, "price_target_summary", "summary")
    saved_files.extend([recommendation_summary_file, earnings_summary_file, price_target_summary_file])
    
    return saved_files


def create_recommendation_summary(recommendation_analysis_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """推奨分析のサマリーを作成"""
    summary_list = []
    
    for ticker, analysis in recommendation_analysis_dict.items():
        summary_list.append({
            'ticker': ticker,
            'has_recommendations': analysis.get('has_recommendations', False),
            'total_recommendations': analysis.get('total_recommendations', 0),
            'latest_recommendation': analysis.get('latest_recommendation', ''),
            'recommendation_trend': analysis.get('recommendation_trend', ''),
            'average_rating': analysis.get('average_rating', 0),
            'strong_buy_ratio': analysis.get('strong_buy_ratio', 0),
            'buy_ratio': analysis.get('buy_ratio', 0),
            'hold_ratio': analysis.get('hold_ratio', 0),
            'sell_ratio': analysis.get('sell_ratio', 0),
            'strong_sell_ratio': analysis.get('strong_sell_ratio', 0)
        })
    
    return pd.DataFrame(summary_list)


def create_earnings_summary(earnings_analysis_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """業績分析のサマリーを作成"""
    summary_list = []
    
    for ticker, analysis in earnings_analysis_dict.items():
        summary_list.append({
            'ticker': ticker,
            'has_earnings_forecasts': analysis.get('has_earnings_forecasts', False),
            'current_quarter_eps': analysis.get('current_quarter_eps', 0),
            'next_quarter_eps': analysis.get('next_quarter_eps', 0),
            'current_year_eps': analysis.get('current_year_eps', 0),
            'next_year_eps': analysis.get('next_year_eps', 0),
            'eps_growth_rate': analysis.get('eps_growth_rate', 0),
            'forecast_accuracy': analysis.get('forecast_accuracy', 0)
        })
    
    return pd.DataFrame(summary_list)


def create_price_target_summary(price_target_analysis_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """価格目標分析のサマリーを作成"""
    summary_list = []
    
    for ticker, analysis in price_target_analysis_dict.items():
        summary_list.append({
            'ticker': ticker,
            'has_price_targets': analysis.get('has_price_targets', False),
            'average_price_target': analysis.get('average_price_target', 0),
            'highest_price_target': analysis.get('highest_price_target', 0),
            'lowest_price_target': analysis.get('lowest_price_target', 0),
            'price_target_upside': analysis.get('price_target_upside', 0),
            'price_target_consensus': analysis.get('price_target_consensus', ''),
            'price_target_count': analysis.get('price_target_count', 0)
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
    print("=== アナリスト予測データ取得開始 ===")
    
    # JPXマスターデータのダウンロードと読み込み
    jpx_downloader = JPXDataDownloader()
    master_data_path = jpx_downloader.download_master_data()
    df_master = pd.read_excel(master_data_path)
    
    if ticker_list is None:
        # ticker_list.csvから銘柄コードを読み込み（ない場合はdata_j.xlsから取得）
        ticker_list = load_ticker_list()
    
    # アナリスト予測データの取得
    data_dict = fetch_analyst_data(ticker_list)
    
    # データの処理と保存
    saved_files = process_and_save_analyst_data(data_dict)
    
    print(f"\n=== 処理完了 ===")
    print(f"保存されたファイル数: {len(saved_files)}")
    print("保存されたファイル:")
    for file_path in saved_files:
        print(f"  - {file_path}")
    
    # サマリーの表示
    recommendation_summary = create_recommendation_summary(data_dict['recommendation_analysis'])
    earnings_summary = create_earnings_summary(data_dict['earnings_analysis'])
    price_target_summary = create_price_target_summary(data_dict['price_target_analysis'])
    
    print("\n=== 推奨分析サマリー ===")
    print(recommendation_summary.head())
    
    print("\n=== 業績予想サマリー ===")
    print(earnings_summary.head())
    
    print("\n=== 価格目標サマリー ===")
    print(price_target_summary.head())
    
    return data_dict, saved_files


if __name__ == "__main__":
    data_dict, saved_files = main()
