"""
テクニカル指標データ取得専用スクリプト
Yahoo Financeから株価データを取得し、各種テクニカル指標を計算・分析します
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


class TechnicalIndicatorsCalculator:
    """テクニカル指標の計算・分析"""
    
    def __init__(self):
        pass
    
    def calculate_moving_averages(self, df: pd.DataFrame) -> pd.DataFrame:
        """移動平均線を計算"""
        result = df.copy()
        
        # 単純移動平均
        result['SMA_5'] = result['Close'].rolling(window=5).mean()
        result['SMA_10'] = result['Close'].rolling(window=10).mean()
        result['SMA_20'] = result['Close'].rolling(window=20).mean()
        result['SMA_50'] = result['Close'].rolling(window=50).mean()
        result['SMA_100'] = result['Close'].rolling(window=100).mean()
        result['SMA_200'] = result['Close'].rolling(window=200).mean()
        
        # 指数移動平均
        result['EMA_12'] = result['Close'].ewm(span=12).mean()
        result['EMA_26'] = result['Close'].ewm(span=26).mean()
        result['EMA_50'] = result['Close'].ewm(span=50).mean()
        
        return result
    
    def calculate_macd(self, df: pd.DataFrame) -> pd.DataFrame:
        """MACDを計算"""
        result = df.copy()
        
        # MACDライン
        result['MACD'] = result['EMA_12'] - result['EMA_26']
        
        # シグナルライン（MACDの9日EMA）
        result['MACD_Signal'] = result['MACD'].ewm(span=9).mean()
        
        # ヒストグラム
        result['MACD_Histogram'] = result['MACD'] - result['MACD_Signal']
        
        return result
    
    def calculate_rsi(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """RSIを計算"""
        result = df.copy()
        
        # 価格変動を計算
        delta = result['Close'].diff()
        
        # 上昇と下降を分離
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        # 平均上昇・下降を計算
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        
        # RSIを計算
        rs = avg_gain / avg_loss
        result['RSI'] = 100 - (100 / (1 + rs))
        
        return result
    
    def calculate_bollinger_bands(self, df: pd.DataFrame, period: int = 20, std_dev: float = 2) -> pd.DataFrame:
        """ボリンジャーバンドを計算"""
        result = df.copy()
        
        # 移動平均
        result['BB_Middle'] = result['Close'].rolling(window=period).mean()
        
        # 標準偏差
        bb_std = result['Close'].rolling(window=period).std()
        
        # バンド
        result['BB_Upper'] = result['BB_Middle'] + (bb_std * std_dev)
        result['BB_Lower'] = result['BB_Middle'] - (bb_std * std_dev)
        
        # バンド幅
        result['BB_Width'] = result['BB_Upper'] - result['BB_Lower']
        
        # バンドポジション
        result['BB_Position'] = (result['Close'] - result['BB_Lower']) / (result['BB_Upper'] - result['BB_Lower'])
        
        return result
    
    def calculate_stochastic(self, df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> pd.DataFrame:
        """ストキャスティクスを計算"""
        result = df.copy()
        
        # 最高値・最安値
        high_14 = result['High'].rolling(window=k_period).max()
        low_14 = result['Low'].rolling(window=k_period).min()
        
        # %K
        result['Stoch_K'] = 100 * ((result['Close'] - low_14) / (high_14 - low_14))
        
        # %D
        result['Stoch_D'] = result['Stoch_K'].rolling(window=d_period).mean()
        
        return result
    
    def calculate_williams_r(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """ウィリアムズ%Rを計算"""
        result = df.copy()
        
        high_14 = result['High'].rolling(window=period).max()
        low_14 = result['Low'].rolling(window=period).min()
        
        result['Williams_R'] = -100 * ((high_14 - result['Close']) / (high_14 - low_14))
        
        return result
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """ATR（Average True Range）を計算"""
        result = df.copy()
        
        # True Rangeを計算
        high_low = result['High'] - result['Low']
        high_close = np.abs(result['High'] - result['Close'].shift())
        low_close = np.abs(result['Low'] - result['Close'].shift())
        
        true_range = np.maximum(high_low, np.maximum(high_close, low_close))
        result['ATR'] = true_range.rolling(window=period).mean()
        
        return result
    
    def calculate_volume_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """出来高指標を計算"""
        result = df.copy()
        
        # 出来高移動平均
        result['Volume_SMA_10'] = result['Volume'].rolling(window=10).mean()
        result['Volume_SMA_20'] = result['Volume'].rolling(window=20).mean()
        
        # 出来高比率
        result['Volume_Ratio'] = result['Volume'] / result['Volume_SMA_20']
        
        # OBV（On Balance Volume）
        result['OBV'] = (result['Volume'] * np.where(result['Close'] > result['Close'].shift(), 1, 
                                                    np.where(result['Close'] < result['Close'].shift(), -1, 0))).cumsum()
        
        return result
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """すべてのテクニカル指標を計算"""
        result = df.copy()
        
        # 移動平均線
        result = self.calculate_moving_averages(result)
        
        # MACD
        result = self.calculate_macd(result)
        
        # RSI
        result = self.calculate_rsi(result)
        
        # ボリンジャーバンド
        result = self.calculate_bollinger_bands(result)
        
        # ストキャスティクス
        result = self.calculate_stochastic(result)
        
        # ウィリアムズ%R
        result = self.calculate_williams_r(result)
        
        # ATR
        result = self.calculate_atr(result)
        
        # 出来高指標
        result = self.calculate_volume_indicators(result)
        
        return result
    
    def analyze_technical_signals(self, df: pd.DataFrame, ticker: Union[int, str]) -> Dict[str, Any]:
        """テクニカルシグナルを分析"""
        if df.empty:
            return {
                'ticker': ticker,
                'has_data': False,
                'trend_signal': '不明',
                'momentum_signal': '不明',
                'volatility_signal': '不明',
                'volume_signal': '不明',
                'overall_signal': '不明'
            }
        
        latest = df.iloc[-1]
        
        # トレンドシグナル
        trend_signal = self._analyze_trend(latest)
        
        # モメンタムシグナル
        momentum_signal = self._analyze_momentum(latest)
        
        # ボラティリティシグナル
        volatility_signal = self._analyze_volatility(latest)
        
        # 出来高シグナル
        volume_signal = self._analyze_volume(latest)
        
        # 総合シグナル
        overall_signal = self._calculate_overall_signal(trend_signal, momentum_signal, volatility_signal, volume_signal)
        
        return {
            'ticker': ticker,
            'has_data': True,
            'trend_signal': trend_signal,
            'momentum_signal': momentum_signal,
            'volatility_signal': volatility_signal,
            'volume_signal': volume_signal,
            'overall_signal': overall_signal,
            'current_price': latest['Close'],
            'rsi': latest.get('RSI', 0),
            'macd': latest.get('MACD', 0),
            'bb_position': latest.get('BB_Position', 0)
        }
    
    def _analyze_trend(self, latest: pd.Series) -> str:
        """トレンドを分析"""
        if pd.isna(latest.get('SMA_20')) or pd.isna(latest.get('SMA_50')):
            return '不明'
        
        if latest['Close'] > latest['SMA_20'] > latest['SMA_50']:
            return '強気'
        elif latest['Close'] < latest['SMA_20'] < latest['SMA_50']:
            return '弱気'
        else:
            return '中立'
    
    def _analyze_momentum(self, latest: pd.Series) -> str:
        """モメンタムを分析"""
        rsi = latest.get('RSI', 50)
        macd = latest.get('MACD', 0)
        macd_signal = latest.get('MACD_Signal', 0)
        
        if rsi > 70 and macd > macd_signal:
            return '過熱'
        elif rsi < 30 and macd < macd_signal:
            return '売られすぎ'
        elif rsi > 50 and macd > macd_signal:
            return '強気'
        elif rsi < 50 and macd < macd_signal:
            return '弱気'
        else:
            return '中立'
    
    def _analyze_volatility(self, latest: pd.Series) -> str:
        """ボラティリティを分析"""
        bb_position = latest.get('BB_Position', 0.5)
        atr = latest.get('ATR', 0)
        
        if bb_position > 0.8:
            return '高ボラティリティ'
        elif bb_position < 0.2:
            return '低ボラティリティ'
        else:
            return '中程度'
    
    def _analyze_volume(self, latest: pd.Series) -> str:
        """出来高を分析"""
        volume_ratio = latest.get('Volume_Ratio', 1)
        
        if volume_ratio > 1.5:
            return '高出来高'
        elif volume_ratio < 0.5:
            return '低出来高'
        else:
            return '通常'
    
    def _calculate_overall_signal(self, trend: str, momentum: str, volatility: str, volume: str) -> str:
        """総合シグナルを計算"""
        signals = [trend, momentum, volatility, volume]
        
        if signals.count('強気') >= 2 or (trend == '強気' and momentum == '強気'):
            return '買いシグナル'
        elif signals.count('弱気') >= 2 or (trend == '弱気' and momentum == '弱気'):
            return '売りシグナル'
        else:
            return '中立'


def fetch_technical_indicators_data(ticker_list: List[Union[int, str]]) -> Dict[str, Any]:
    """複数銘柄のテクニカル指標データを一括取得"""
    yahoo_downloader = YahooFinanceDownloader()
    calculator = TechnicalIndicatorsCalculator()
    
    all_price_data = {}
    all_indicators_data = {}
    all_signals = {}
    
    print(f"テクニカル指標データを取得中... {len(ticker_list)}銘柄")
    
    for i, ticker in enumerate(ticker_list):
        print(f"処理中: {ticker} ({i+1}/{len(ticker_list)})")
        
        try:
            # 株価データを取得（増分更新）
            price_data = yahoo_downloader.get_technical_indicators_incremental(ticker)
            
            if price_data.empty:
                print(f"  ⚠️ {ticker} の株価データが取得できませんでした（銘柄が存在しない可能性があります）")
                continue
            
            # テクニカル指標を計算
            indicators_data = calculator.calculate_all_indicators(price_data)
            all_indicators_data[ticker] = indicators_data
            
            # シグナルを分析
            signals = calculator.analyze_technical_signals(indicators_data, ticker)
            all_signals[ticker] = signals
            
            print(f"  ✓ {ticker} のテクニカル指標計算完了")
            
        except Exception as e:
            print(f"  ✗ {ticker} のデータ取得に失敗: {e}")
            continue
    
    return {
        'indicators_data': all_indicators_data,
        'signals': all_signals
    }


def process_and_save_technical_indicators_data(data_dict: Dict[str, Any]) -> List[str]:
    """テクニカル指標データを処理してCSVファイルに保存"""
    data_exporter = DataExporter()
    saved_files = []
    
    # 各銘柄のデータを個別に保存
    for ticker in data_dict['indicators_data'].keys():
        print(f"銘柄 {ticker} のテクニカル指標データを保存中...")
        
        # テクニカル指標データを保存
        if ticker in data_dict['indicators_data']:
            indicators_data = data_dict['indicators_data'][ticker]
            file_path = data_exporter.save_to_csv(indicators_data, "technical_indicators", "technical_indicators", ticker)
            saved_files.append(file_path)
        
        # シグナル分析データを保存
        if ticker in data_dict['signals']:
            signals = data_dict['signals'][ticker]
            signals_df = pd.DataFrame([signals])
            file_path = data_exporter.save_to_csv(signals_df, "technical_signals", "technical_indicators", ticker)
            saved_files.append(file_path)
    
    # 全体サマリーを作成
    signals_summary = create_signals_summary(data_dict['signals'])
    
    # サマリーを保存
    signals_summary_file = data_exporter.save_to_csv(signals_summary, "technical_signals_summary", "summary")
    saved_files.append(signals_summary_file)
    
    return saved_files


def create_signals_summary(signals_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """テクニカルシグナルのサマリーを作成"""
    summary_list = []
    
    for ticker, signals in signals_dict.items():
        summary_list.append({
            'ticker': ticker,
            'trend_signal': signals.get('trend_signal', '不明'),
            'momentum_signal': signals.get('momentum_signal', '不明'),
            'volatility_signal': signals.get('volatility_signal', '不明'),
            'volume_signal': signals.get('volume_signal', '不明'),
            'overall_signal': signals.get('overall_signal', '不明'),
            'current_price': signals.get('current_price', 0),
            'rsi': signals.get('rsi', 0),
            'macd': signals.get('macd', 0),
            'bb_position': signals.get('bb_position', 0)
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
    print("=== テクニカル指標データ取得開始 ===")
    
    # JPXマスターデータのダウンロードと読み込み
    jpx_downloader = JPXDataDownloader()
    master_data_path = jpx_downloader.download_master_data()
    df_master = pd.read_excel(master_data_path)
    
    if ticker_list is None:
        # ticker_list.csvから銘柄コードを読み込み（ない場合はdata_j.xlsから取得）
        ticker_list = load_ticker_list()
    
    # テクニカル指標データの取得
    data_dict = fetch_technical_indicators_data(ticker_list)
    
    # データの処理と保存
    saved_files = process_and_save_technical_indicators_data(data_dict)
    
    print(f"\n=== 処理完了 ===")
    print(f"保存されたファイル数: {len(saved_files)}")
    print("保存されたファイル:")
    for file_path in saved_files:
        print(f"  - {file_path}")
    
    # サマリーの表示
    signals_summary = create_signals_summary(data_dict['signals'])
    
    print("\n=== テクニカルシグナルサマリー ===")
    print(signals_summary.head())
    
    return data_dict, saved_files


if __name__ == "__main__":
    data_dict, saved_files = main()
