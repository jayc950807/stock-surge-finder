"""
Step 3: 다운로드된 주가 데이터에서 하루 100% 이상 급등한 모든 이벤트를 찾습니다.

계산 방법:
  일일 수익률 = (당일 종가 - 전일 종가) / 전일 종가 × 100
  수익률 >= 100% 인 경우를 필터링
"""

import pandas as pd
import os
from datetime import datetime


# ===== 설정 =====
DATA_DIR = "data"
PRICE_DIR = os.path.join(DATA_DIR, "prices")
OUTPUT_FILE = os.path.join(DATA_DIR, "surge_events.csv")
SUMMARY_FILE = os.path.join(DATA_DIR, "summary.txt")
MIN_GAIN_PCT = 100.0  # 최소 상승률 (%)


def analyze_ticker(ticker, filepath):
    """개별 티커의 주가 데이터를 분석하여 100%+ 급등 이벤트를 찾습니다."""
    try:
        df = pd.read_csv(filepath, index_col=0, parse_dates=True)

        if "Close" not in df.columns or len(df) < 2:
            return []

        # 일일 수익률 계산
        df["daily_return_pct"] = df["Close"].pct_change() * 100

        # 100% 이상 급등 필터링
        surges = df[df["daily_return_pct"] >= MIN_GAIN_PCT]

        events = []
        for date, row in surges.iterrows():
            # 전일 종가 가져오기
            idx = df.index.get_loc(date)
            prev_close = df.iloc[idx - 1]["Close"] if idx > 0 else None

            events.append(
                {
                    "ticker": ticker,
                    "date": date.strftime("%Y-%m-%d"),
                    "gain_pct": round(row["daily_return_pct"], 2),
                    "close_price": round(row["Close"], 4),
                    "prev_close": round(prev_close, 4) if prev_close else None,
                }
            )

        return events

    except Exception as e:
        return []


def main():
    if not os.path.exists(PRICE_DIR):
        print("오류: data/prices/ 폴더가 없습니다.")
        print("먼저 step2_download_prices.py를 실행해 주세요.")
        return

    # 모든 가격 파일 목록
    price_files = [f for f in os.listdir(PRICE_DIR) if f.endswith(".csv")]
    print(f"총 {len(price_files)}개 티커의 주가 데이터를 분석합니다...")
    print(f"기준: 하루 {MIN_GAIN_PCT}% 이상 상승 이벤트 탐색\n")

    all_events = []
    tickers_with_events = set()

    for i, filename in enumerate(price_files):
        ticker = filename.replace(".csv", "")
        filepath = os.path.join(PRICE_DIR, filename)

        events = analyze_ticker(ticker, filepath)
        if events:
            all_events.extend(events)
            tickers_with_events.add(ticker)

        # 진행률 표시 (500개마다)
        if (i + 1) % 500 == 0:
            print(f"  {i + 1}/{len(price_files)} 분석 완료... (현재까지 {len(all_events)}건 발견)")

    # 결과를 DataFrame으로 변환
    if all_events:
        result_df = pd.DataFrame(all_events)
        result_df = result_df.sort_values(["date", "ticker"]).reset_index(drop=True)

        # CSV 저장
        result_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

        # 요약 통계
        summary_lines = [
            "=" * 60,
            "  주가 100% 이상 급등 이벤트 분석 결과",
            "=" * 60,
            f"",
            f"분석 기간: 2021-01-01 ~ 2026-04-18",
            f"분석 티커 수: {len(price_files)}개",
            f"",
            f"총 이벤트 수: {len(all_events)}건",
            f"해당 티커 수: {len(tickers_with_events)}개",
            f"",
            "--- 연도별 분포 ---",
        ]

        result_df["year"] = pd.to_datetime(result_df["date"]).dt.year
        yearly = result_df["year"].value_counts().sort_index()
        for year, count in yearly.items():
            summary_lines.append(f"  {year}년: {count}건")

        summary_lines.append("")
        summary_lines.append("--- 상승률 상위 20 이벤트 ---")
        top20 = result_df.nlargest(20, "gain_pct")
        for _, row in top20.iterrows():
            summary_lines.append(
                f"  {row['date']} | {row['ticker']:>6s} | +{row['gain_pct']:,.1f}%"
            )

        summary_lines.append("")
        summary_lines.append("--- 가장 많이 급등한 티커 (상위 10) ---")
        ticker_counts = result_df["ticker"].value_counts().head(10)
        for ticker, count in ticker_counts.items():
            summary_lines.append(f"  {ticker}: {count}회")

        summary_text = "\n".join(summary_lines)
        print(summary_text)

        # 요약 파일 저장
        with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
            f.write(summary_text)

        print(f"\n결과 저장 완료:")
        print(f"  - 이벤트 목록: {OUTPUT_FILE}")
        print(f"  - 요약 보고서: {SUMMARY_FILE}")

    else:
        print("100% 이상 급등한 이벤트를 찾지 못했습니다.")


if __name__ == "__main__":
    main()
