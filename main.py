#!/usr/bin/env python3
"""
日本株価データ取得システム - メインスクリプト

このスクリプトは、株価データと財務データの取得を統合的に実行します。
"""

import sys
import os
import pandas as pd
from pathlib import Path
from typing import List, Optional, Union

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from scripts.japan_stocks_fetcher import main as fetch_stock_data
from scripts.financial_data_fetcher import main as fetch_financial_data
from scripts.company_dividend_fetcher import main as fetch_company_dividend_data
from scripts.analyst_data_fetcher import main as fetch_analyst_data
from scripts.technical_indicators_fetcher import main as fetch_technical_indicators_data
from scripts.news_sentiment_fetcher import main as fetch_news_sentiment_data


def load_ticker_list(file_path: str = "data/ticker_list.csv") -> List[Union[int, str]]:
    """ticker_list.csvから銘柄コードを読み込み、ない場合はdata_j.xlsから取得"""
    try:
        df = pd.read_csv(file_path)
        return df['コード'].tolist()
    except FileNotFoundError:
        print(f"警告: {file_path} が見つかりません。data_j.xlsから銘柄を取得します。")
        # data_j.xlsから銘柄を取得（有効な銘柄のみフィルタリング）
        from scripts.data_downloaders import JPXDataDownloader
        jpx_downloader = JPXDataDownloader()
        master_data_path = jpx_downloader.download_master_data()
        df_master = pd.read_excel(master_data_path)
        # プライム市場の銘柄のみを取得（より安全）
        prime_stocks = df_master[df_master['市場・商品区分'] == 'プライム（内国株式）']
        return prime_stocks['コード'].head(10).tolist()  # 最初の10銘柄のみ
    except Exception as e:
        print(f"警告: {file_path} の読み込みに失敗しました: {e}。data_j.xlsから銘柄を取得します。")
        # data_j.xlsから銘柄を取得（有効な銘柄のみフィルタリング）
        from scripts.data_downloaders import JPXDataDownloader
        jpx_downloader = JPXDataDownloader()
        master_data_path = jpx_downloader.download_master_data()
        df_master = pd.read_excel(master_data_path)
        # プライム市場の銘柄のみを取得（より安全）
        prime_stocks = df_master[df_master['市場・商品区分'] == 'プライム（内国株式）']
        return prime_stocks['コード'].head(10).tolist()  # 最初の10銘柄のみ


def main():
    """メイン処理"""
    print("=== 日本株価データ取得システム ===")
    print("株価データ、財務データ、企業基本情報・配当データ、アナリスト予測データ、テクニカル指標データ、ニュース・センチメントデータを取得します...\n")
    
    # ticker_list.csvから銘柄コードを読み込み
    ticker_list = load_ticker_list()
    
    try:
        # 1. 株価データの取得
        print("📈 株価データを取得中...")
        stock_df, stock_pivot = fetch_stock_data()
        print("✅ 株価データの取得が完了しました\n")
        
        # # 2. 財務データの取得
        # print("💰 財務データを取得中...")
        # financial_data, financial_saved_files = fetch_financial_data()
        # print("✅ 財務データの取得が完了しました\n")
        
        # 3. 企業基本情報・配当データの取得
        print("🏢 企業基本情報・配当データを取得中...")
        company_dividend_data, company_dividend_saved_files = fetch_company_dividend_data()
        print("✅ 企業基本情報・配当データの取得が完了しました\n")
        
        # 4. アナリスト予測データの取得
        print("📊 アナリスト予測データを取得中...")
        analyst_data, analyst_saved_files = fetch_analyst_data()
        print("✅ アナリスト予測データの取得が完了しました\n")
        
        # 5. テクニカル指標データの取得
        print("📈 テクニカル指標データを取得中...")
        technical_data, technical_saved_files = fetch_technical_indicators_data()
        print("✅ テクニカル指標データの取得が完了しました\n")
        
        # 6. ニュース・センチメントデータの取得
        print("📰 ニュース・センチメントデータを取得中...")
        news_sentiment_data, news_sentiment_saved_files = fetch_news_sentiment_data()
        print("✅ ニュース・センチメントデータの取得が完了しました\n")
        
        # 7. 結果のサマリー表示
        print("=== 処理完了サマリー ===")
        if not stock_df.empty:
            print(f"📊 取得した銘柄数: {len(stock_df['ticker'].unique())}")
            print(f"📅 株価データ期間: {stock_df['Date'].min()} ～ {stock_df['Date'].max()}")
        else:
            print("📊 取得した銘柄数: 0（すべての銘柄で404エラーが発生しました）")
        print(f"💾 保存されたファイル数: {len(company_dividend_saved_files) + len(analyst_saved_files) + len(technical_saved_files) + len(news_sentiment_saved_files)}")
        print(f"📁 出力ディレクトリ: {project_root / 'output'}")
        
        print("\n🎉 すべての処理が正常に完了しました！")
        print("⚠️ 404エラーが発生した銘柄は自動的にスキップされました")
        
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")
        sys.exit(1)


def fetch_stock_data_only():
    """株価データのみを取得"""
    print("=== 株価データ取得 ===")
    try:
        stock_df, stock_pivot = fetch_stock_data()
        print("✅ 株価データの取得が完了しました")
        return stock_df, stock_pivot
    except Exception as e:
        print(f"❌ 株価データの取得でエラーが発生しました: {e}")
        sys.exit(1)


def fetch_financial_data_only():
    """財務データのみを取得"""
    print("=== 財務データ取得 ===")
    try:
        financial_data, saved_files = fetch_financial_data()
        print("✅ 財務データの取得が完了しました")
        return financial_data, saved_files
    except Exception as e:
        print(f"❌ 財務データの取得でエラーが発生しました: {e}")
        sys.exit(1)


def fetch_company_dividend_data_only():
    """企業基本情報・配当データのみを取得"""
    print("=== 企業基本情報・配当データ取得 ===")
    try:
        company_dividend_data, saved_files = fetch_company_dividend_data()
        print("✅ 企業基本情報・配当データの取得が完了しました")
        return company_dividend_data, saved_files
    except Exception as e:
        print(f"❌ 企業基本情報・配当データの取得でエラーが発生しました: {e}")
        sys.exit(1)


def fetch_analyst_data_only():
    """アナリスト予測データのみを取得"""
    print("=== アナリスト予測データ取得 ===")
    try:
        analyst_data, saved_files = fetch_analyst_data()
        print("✅ アナリスト予測データの取得が完了しました")
        return analyst_data, saved_files
    except Exception as e:
        print(f"❌ アナリスト予測データの取得でエラーが発生しました: {e}")
        sys.exit(1)


def fetch_technical_indicators_data_only():
    """テクニカル指標データのみを取得"""
    print("=== テクニカル指標データ取得 ===")
    try:
        technical_data, saved_files = fetch_technical_indicators_data()
        print("✅ テクニカル指標データの取得が完了しました")
        return technical_data, saved_files
    except Exception as e:
        print(f"❌ テクニカル指標データの取得でエラーが発生しました: {e}")
        sys.exit(1)


def fetch_news_sentiment_data_only():
    """ニュース・センチメントデータのみを取得"""
    print("=== ニュース・センチメントデータ取得 ===")
    try:
        news_sentiment_data, saved_files = fetch_news_sentiment_data()
        print("✅ ニュース・センチメントデータの取得が完了しました")
        return news_sentiment_data, saved_files
    except Exception as e:
        print(f"❌ ニュース・センチメントデータの取得でエラーが発生しました: {e}")
        sys.exit(1)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="日本株価データ取得システム")
    parser.add_argument(
        "--mode", 
        choices=["all", "stock", "financial", "company_dividend", "analyst", "technical", "news"], 
        default="all",
        help="実行モード: all=すべて, stock=株価のみ, financial=財務のみ, company_dividend=企業基本情報・配当のみ, analyst=アナリスト予測のみ, technical=テクニカル指標のみ, news=ニュース・センチメントのみ"
    )
    parser.add_argument(
        "--tickers",
        nargs="+",
        type=int,
        help="取得する銘柄コードのリスト (例: --tickers 7203 8306 9984)"
    )
    
    args = parser.parse_args()
    
    if args.mode == "all":
        main()
    elif args.mode == "stock":
        fetch_stock_data_only()
    elif args.mode == "financial":
        fetch_financial_data_only()
    elif args.mode == "company_dividend":
        fetch_company_dividend_data_only()
    elif args.mode == "analyst":
        fetch_analyst_data_only()
    elif args.mode == "technical":
        fetch_technical_indicators_data_only()
    elif args.mode == "news":
        fetch_news_sentiment_data_only()
