"""
ニュース・センチメントデータ取得専用スクリプト
Yahoo Financeからニュースデータを取得し、センチメント分析を実行します
"""

import pandas as pd
import sys
from pathlib import Path
from typing import List, Tuple, Optional, Union, Dict, Any
import numpy as np
from datetime import datetime, timedelta
import re
from collections import Counter

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from scripts.data_downloaders import JPXDataDownloader, YahooFinanceDownloader
from scripts.data_processors import DataExporter


class SentimentAnalyzer:
    """センチメント分析クラス"""
    
    def __init__(self):
        # ポジティブキーワード（日本語・英語）
        self.positive_keywords = {
            'japanese': [
                '上昇', '成長', '好調', '改善', '増加', '利益', '成功', '好材料', '買い', '強気',
                '期待', '有望', '堅調', '回復', '拡大', '順調', '好業績', '高配当', '優良',
                'breakthrough', 'growth', 'profit', 'success', 'positive', 'strong', 'increase',
                'improve', 'gain', 'rise', 'up', 'bullish', 'optimistic', 'favorable'
            ],
            'english': [
                'breakthrough', 'growth', 'profit', 'success', 'positive', 'strong', 'increase',
                'improve', 'gain', 'rise', 'up', 'bullish', 'optimistic', 'favorable',
                'excellent', 'outstanding', 'robust', 'solid', 'healthy', 'promising'
            ]
        }
        
        # ネガティブキーワード（日本語・英語）
        self.negative_keywords = {
            'japanese': [
                '下落', '減少', '悪化', '損失', '失敗', '売り', '弱気', '懸念', 'リスク',
                '不安', '低迷', '減益', '赤字', '不調', '悪材料', '警戒', '慎重', '危険',
                'decline', 'loss', 'negative', 'weak', 'decrease', 'fall', 'down', 'bearish',
                'pessimistic', 'concern', 'risk', 'danger', 'crisis', 'trouble'
            ],
            'english': [
                'decline', 'loss', 'negative', 'weak', 'decrease', 'fall', 'down', 'bearish',
                'pessimistic', 'concern', 'risk', 'danger', 'crisis', 'trouble', 'problem',
                'challenge', 'difficulty', 'struggle', 'disappoint', 'worry', 'fear'
            ]
        }
        
        # ニュートラルキーワード
        self.neutral_keywords = {
            'japanese': ['維持', '横ばい', '安定', '継続', '計画', '発表', '報告', '予定'],
            'english': ['maintain', 'stable', 'continue', 'plan', 'announce', 'report', 'schedule']
        }
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """テキストのセンチメントを分析"""
        if not text or pd.isna(text):
            return {
                'sentiment': 'neutral',
                'sentiment_score': 0.0,
                'confidence': 0.0,
                'positive_count': 0,
                'negative_count': 0,
                'neutral_count': 0
            }
        
        text_lower = text.lower()
        
        # キーワードカウント
        positive_count = self._count_keywords(text_lower, self.positive_keywords)
        negative_count = self._count_keywords(text_lower, self.negative_keywords)
        neutral_count = self._count_keywords(text_lower, self.neutral_keywords)
        
        # センチメントスコア計算
        total_keywords = positive_count + negative_count + neutral_count
        if total_keywords == 0:
            sentiment_score = 0.0
            sentiment = 'neutral'
            confidence = 0.0
        else:
            sentiment_score = (positive_count - negative_count) / total_keywords
            confidence = min(total_keywords / 10, 1.0)  # 最大1.0
            
            if sentiment_score > 0.1:
                sentiment = 'positive'
            elif sentiment_score < -0.1:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
        
        return {
            'sentiment': sentiment,
            'sentiment_score': sentiment_score,
            'confidence': confidence,
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count
        }
    
    def _count_keywords(self, text: str, keyword_dict: Dict[str, List[str]]) -> int:
        """キーワードをカウント"""
        count = 0
        for lang_keywords in keyword_dict.values():
            for keyword in lang_keywords:
                count += text.count(keyword.lower())
        return count
    
    def analyze_news_sentiment(self, news_list: List[Dict[str, Any]], ticker: Union[int, str]) -> Dict[str, Any]:
        """ニュースリストのセンチメントを分析"""
        if not news_list:
            return {
                'ticker': ticker,
                'has_news': False,
                'total_news': 0,
                'positive_news': 0,
                'negative_news': 0,
                'neutral_news': 0,
                'overall_sentiment': 'neutral',
                'sentiment_score': 0.0,
                'confidence': 0.0,
                'recent_sentiment_trend': 'stable'
            }
        
        # 各ニュースのセンチメントを分析
        news_analyses = []
        for news in news_list:
            title = news.get('title', '')
            summary = news.get('summary', '')
            combined_text = f"{title} {summary}"
            
            analysis = self.analyze_sentiment(combined_text)
            analysis['news_id'] = news.get('uuid', '')
            analysis['title'] = title
            analysis['published_date'] = news.get('providerPublishTime', 0)
            news_analyses.append(analysis)
        
        # 全体のセンチメントを計算
        total_news = len(news_analyses)
        positive_news = sum(1 for analysis in news_analyses if analysis['sentiment'] == 'positive')
        negative_news = sum(1 for analysis in news_analyses if analysis['sentiment'] == 'negative')
        neutral_news = sum(1 for analysis in news_analyses if analysis['sentiment'] == 'neutral')
        
        # 重み付きセンチメントスコア
        weighted_scores = [analysis['sentiment_score'] * analysis['confidence'] for analysis in news_analyses]
        overall_sentiment_score = np.mean(weighted_scores) if weighted_scores else 0.0
        
        # 全体のセンチメント判定
        if overall_sentiment_score > 0.1:
            overall_sentiment = 'positive'
        elif overall_sentiment_score < -0.1:
            overall_sentiment = 'negative'
        else:
            overall_sentiment = 'neutral'
        
        # 信頼度
        confidence = np.mean([analysis['confidence'] for analysis in news_analyses]) if news_analyses else 0.0
        
        # 最近のトレンド分析（最新5件）
        recent_analyses = news_analyses[-5:] if len(news_analyses) >= 5 else news_analyses
        recent_sentiment_trend = self._analyze_sentiment_trend(recent_analyses)
        
        return {
            'ticker': ticker,
            'has_news': True,
            'total_news': total_news,
            'positive_news': positive_news,
            'negative_news': negative_news,
            'neutral_news': neutral_news,
            'overall_sentiment': overall_sentiment,
            'sentiment_score': overall_sentiment_score,
            'confidence': confidence,
            'recent_sentiment_trend': recent_sentiment_trend,
            'news_analyses': news_analyses
        }
    
    def _analyze_sentiment_trend(self, recent_analyses: List[Dict[str, Any]]) -> str:
        """最近のセンチメントトレンドを分析"""
        if len(recent_analyses) < 2:
            return 'stable'
        
        # 時系列でセンチメントスコアを取得
        scores = [analysis['sentiment_score'] for analysis in recent_analyses]
        
        # トレンドを判定
        if len(scores) >= 3:
            recent_avg = np.mean(scores[-2:])
            earlier_avg = np.mean(scores[:-2])
            
            if recent_avg > earlier_avg + 0.1:
                return 'improving'
            elif recent_avg < earlier_avg - 0.1:
                return 'deteriorating'
            else:
                return 'stable'
        else:
            return 'stable'


class NewsProcessor:
    """ニュースデータの処理・分析"""
    
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
    
    def process_news_data(self, news_list: List[Dict[str, Any]], ticker: Union[int, str]) -> Dict[str, Any]:
        """ニュースデータを処理"""
        if not news_list:
            return {
                'ticker': ticker,
                'has_news': False,
                'total_news': 0,
                'news_frequency': 'low',
                'recent_news_count': 0,
                'news_diversity': 0.0
            }
        
        # ニュースの基本統計
        total_news = len(news_list)
        
        # 最近のニュース数（過去7日）
        recent_date = datetime.now() - timedelta(days=7)
        recent_news_count = sum(1 for news in news_list 
                              if news.get('providerPublishTime', 0) > recent_date.timestamp())
        
        # ニュース頻度の判定
        if recent_news_count >= 5:
            news_frequency = 'high'
        elif recent_news_count >= 2:
            news_frequency = 'medium'
        else:
            news_frequency = 'low'
        
        # ニュースの多様性（タイトルのユニークさ）
        titles = [news.get('title', '') for news in news_list]
        unique_titles = set(titles)
        news_diversity = len(unique_titles) / len(titles) if titles else 0.0
        
        # センチメント分析
        sentiment_analysis = self.sentiment_analyzer.analyze_news_sentiment(news_list, ticker)
        
        return {
            'ticker': ticker,
            'has_news': True,
            'total_news': total_news,
            'news_frequency': news_frequency,
            'recent_news_count': recent_news_count,
            'news_diversity': news_diversity,
            **sentiment_analysis
        }


def fetch_news_sentiment_data(ticker_list: List[Union[int, str]]) -> Dict[str, Any]:
    """複数銘柄のニュース・センチメントデータを一括取得"""
    yahoo_downloader = YahooFinanceDownloader()
    news_processor = NewsProcessor()
    
    all_news_data = {}
    all_news_analysis = {}
    
    print(f"ニュース・センチメントデータを取得中... {len(ticker_list)}銘柄")
    
    for i, ticker in enumerate(ticker_list):
        print(f"処理中: {ticker} ({i+1}/{len(ticker_list)})")
        
        try:
            # ニュースデータを取得（増分更新）
            news_data = yahoo_downloader.get_news_data_incremental(ticker)
            
            if not news_data:
                print(f"  ⚠️ {ticker} のニュースデータが取得できませんでした（銘柄が存在しない可能性があります）")
                continue
            
            # ニュースデータを処理
            news_analysis = news_processor.process_news_data(news_data, ticker)
            all_news_data[ticker] = news_data
            all_news_analysis[ticker] = news_analysis
            
            print(f"  ✓ {ticker} のニュース・センチメント分析完了")
            
        except Exception as e:
            print(f"  ✗ {ticker} のデータ取得に失敗: {e}")
            continue
    
    return {
        'news_data': all_news_data,
        'news_analysis': all_news_analysis
    }


def process_and_save_news_sentiment_data(data_dict: Dict[str, Any]) -> List[str]:
    """ニュース・センチメントデータを処理してCSVファイルに保存"""
    data_exporter = DataExporter()
    saved_files = []
    
    # 各銘柄のデータを個別に保存
    for ticker in data_dict['news_data'].keys():
        print(f"銘柄 {ticker} のニュース・センチメントデータを保存中...")
        
        # ニュースデータを保存
        if ticker in data_dict['news_data']:
            news_data = data_dict['news_data'][ticker]
            news_df = pd.DataFrame(news_data)
            file_path = data_exporter.save_to_csv(news_df, "news_data", "news_sentiment", ticker)
            saved_files.append(file_path)
        
        # ニュース分析データを保存
        if ticker in data_dict['news_analysis']:
            news_analysis = data_dict['news_analysis'][ticker]
            analysis_df = pd.DataFrame([news_analysis])
            file_path = data_exporter.save_to_csv(analysis_df, "news_analysis", "news_sentiment", ticker)
            saved_files.append(file_path)
    
    # 全体サマリーを作成
    news_summary = create_news_summary(data_dict['news_analysis'])
    
    # サマリーを保存
    news_summary_file = data_exporter.save_to_csv(news_summary, "news_sentiment_summary", "summary")
    saved_files.append(news_summary_file)
    
    return saved_files


def create_news_summary(news_analysis_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """ニュース・センチメント分析のサマリーを作成"""
    summary_list = []
    
    for ticker, analysis in news_analysis_dict.items():
        summary_list.append({
            'ticker': ticker,
            'has_news': analysis.get('has_news', False),
            'total_news': analysis.get('total_news', 0),
            'positive_news': analysis.get('positive_news', 0),
            'negative_news': analysis.get('negative_news', 0),
            'neutral_news': analysis.get('neutral_news', 0),
            'overall_sentiment': analysis.get('overall_sentiment', 'neutral'),
            'sentiment_score': analysis.get('sentiment_score', 0.0),
            'confidence': analysis.get('confidence', 0.0),
            'recent_sentiment_trend': analysis.get('recent_sentiment_trend', 'stable'),
            'news_frequency': analysis.get('news_frequency', 'low'),
            'recent_news_count': analysis.get('recent_news_count', 0),
            'news_diversity': analysis.get('news_diversity', 0.0)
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
    print("=== ニュース・センチメントデータ取得開始 ===")
    
    # JPXマスターデータのダウンロードと読み込み
    jpx_downloader = JPXDataDownloader()
    master_data_path = jpx_downloader.download_master_data()
    df_master = pd.read_excel(master_data_path)
    
    if ticker_list is None:
        # ticker_list.csvから銘柄コードを読み込み（ない場合はdata_j.xlsから取得）
        ticker_list = load_ticker_list()
    
    # ニュース・センチメントデータの取得
    data_dict = fetch_news_sentiment_data(ticker_list)
    
    # データの処理と保存
    saved_files = process_and_save_news_sentiment_data(data_dict)
    
    print(f"\n=== 処理完了 ===")
    print(f"保存されたファイル数: {len(saved_files)}")
    print("保存されたファイル:")
    for file_path in saved_files:
        print(f"  - {file_path}")
    
    # サマリーの表示
    news_summary = create_news_summary(data_dict['news_analysis'])
    
    print("\n=== ニュース・センチメントサマリー ===")
    print(news_summary.head())
    
    return data_dict, saved_files


if __name__ == "__main__":
    data_dict, saved_files = main()
