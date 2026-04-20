"""
Step 2: 수집된 티커들의 주가 데이터를 다운로드합니다.
기간: 2021-01-01 ~ 2026-04-18
yfinance를 사용하며, 배치 단위로 처리하여 API 부하를 줄입니다.

※ 전체 다운로드에 2~6시간 소요될 수 있습니다.
   중간에 중단해도 이미 받은 데이터는 보존됩니다 (이어받기 지원).
"""

import pandas as pd
import yfinance as yf
import os
import time
import json
from datetime import datetime


# ===== 설정 =====
START_DATE = "2021-01-01"
END_DATE = "2026-04-19"  # yfinance는 end date를 포함하지 않으므로 하루 뒤로
BATCH_SIZE = 50  # 한 번에 다운로드할 티커 수
SLEEP_BETWEEN_BATCHES = 2  # 배치 사이 대기 시간(초)
DATA_DIR = "data"
PRICE_DIR = os.path.join(DATA_DIR, "prices")
PROGRESS_FILE = os.path.join(DATA_DIR, "download_progress.json")


def load_progress():
    """이전 진행 상황을 불러옵니다 (이어받기용)."""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            return json.load(f)
    return {"completed_tickers": [], "failed_tickers": []}


def save_progress(progress):
    """진행 상황을 저장합니다."""
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f)


def download_batch(tickers_batch, batch_num, total_batches):
    """티커 배치를 다운로드합니다."""
    tickers_str = " ".join(tickers_batch)
    print(
        f"\n[배치 {batch_num}/{total_batches}] {len(tickers_batch)}개 티커 다운로드 중..."
    )
    print(f"  티커: {tickers_str[:80]}{'...' if len(tickers_str) > 80 else ''}")

    try:
        data = yf.download(
            tickers_str,
            start=START_DATE,
            end=END_DATE,
            group_by="ticker",
            auto_adjust=True,
            threads=True,
            progress=False,
        )
        return data
    except Exception as e:
        print(f"  배치 다운로드 실패: {e}")
        return None


def extract_and_save_ticker_data(data, ticker, price_dir):
    """다운로드된 데이터에서 개별 티커 데이터를 추출하여 저장합니다."""
    try:
        if isinstance(data.columns, pd.MultiIndex):
            # 여러 티커가 있는 경우
            if ticker in data.columns.get_level_values(0):
                ticker_data = data[ticker].dropna(how="all")
            else:
                return False
        else:
            # 단일 티커인 경우
            ticker_data = data.dropna(how="all")

        if ticker_data is None or len(ticker_data) == 0:
            return False

        # Close 컬럼이 있는지 확인
        if "Close" not in ticker_data.columns:
            return False

        # 유효한 Close 데이터가 있는지 확인
        valid_closes = ticker_data["Close"].dropna()
        if len(valid_closes) < 2:
            return False

        # 저장 (Close만 저장하여 용량 절약)
        save_data = ticker_data[["Close"]].dropna()
        save_path = os.path.join(price_dir, f"{ticker}.csv")
        save_data.to_csv(save_path)
        return True

    except Exception:
        return False


def main():
    # 티커 목록 로드
    tickers_file = os.path.join(DATA_DIR, "tickers.csv")
    if not os.path.exists(tickers_file):
        print("오류: data/tickers.csv 파일이 없습니다.")
        print("먼저 step1_get_tickers.py를 실행해 주세요.")
        return

    tickers_df = pd.read_csv(tickers_file)
    all_tickers = tickers_df["ticker"].tolist()
    print(f"총 {len(all_tickers)}개 티커의 주가 데이터를 다운로드합니다.")
    print(f"기간: {START_DATE} ~ {END_DATE}")
    print(f"배치 크기: {BATCH_SIZE}")
    print(f"예상 소요 시간: {len(all_tickers) // BATCH_SIZE * (SLEEP_BETWEEN_BATCHES + 3) // 60}분 ~ "
          f"{len(all_tickers) // BATCH_SIZE * (SLEEP_BETWEEN_BATCHES + 8) // 60}분")

    # 가격 데이터 폴더 생성
    os.makedirs(PRICE_DIR, exist_ok=True)

    # 이전 진행 상황 로드
    progress = load_progress()
    completed = set(progress["completed_tickers"])
    failed = set(progress["failed_tickers"])

    # 아직 처리하지 않은 티커만 필터링
    remaining_tickers = [t for t in all_tickers if t not in completed]
    print(f"이미 완료: {len(completed)}개 | 남은 티커: {len(remaining_tickers)}개")

    if len(remaining_tickers) == 0:
        print("모든 티커의 다운로드가 이미 완료되었습니다!")
        return

    # 배치 단위로 처리
    batches = [
        remaining_tickers[i : i + BATCH_SIZE]
        for i in range(0, len(remaining_tickers), BATCH_SIZE)
    ]
    total_batches = len(batches)
    success_count = 0
    fail_count = 0

    for batch_idx, batch in enumerate(batches, 1):
        data = download_batch(batch, batch_idx, total_batches)

        if data is not None and len(data) > 0:
            for ticker in batch:
                saved = extract_and_save_ticker_data(data, ticker, PRICE_DIR)
                if saved:
                    completed.add(ticker)
                    success_count += 1
                else:
                    failed.add(ticker)
                    fail_count += 1
        else:
            # 배치 전체 실패 시 개별 다운로드 시도
            for ticker in batch:
                try:
                    single_data = yf.download(
                        ticker,
                        start=START_DATE,
                        end=END_DATE,
                        auto_adjust=True,
                        progress=False,
                    )
                    if single_data is not None and len(single_data) > 0:
                        save_data = single_data[["Close"]].dropna()
                        if len(save_data) >= 2:
                            save_path = os.path.join(PRICE_DIR, f"{ticker}.csv")
                            save_data.to_csv(save_path)
                            completed.add(ticker)
                            success_count += 1
                            continue
                except Exception:
                    pass
                failed.add(ticker)
                fail_count += 1

        # 진행 상황 저장
        progress["completed_tickers"] = list(completed)
        progress["failed_tickers"] = list(failed)
        save_progress(progress)

        # 진행률 출력
        total_done = len(completed)
        pct = total_done / len(all_tickers) * 100
        print(f"  진행률: {pct:.1f}% ({total_done}/{len(all_tickers)}) | 성공: {success_count} | 실패: {fail_count}")

        # API 부하 방지를 위한 대기
        if batch_idx < total_batches:
            time.sleep(SLEEP_BETWEEN_BATCHES)

    print(f"\n===== 다운로드 완료 =====")
    print(f"성공: {success_count}개")
    print(f"실패: {fail_count}개")
    print(f"가격 데이터 저장 위치: {PRICE_DIR}/")


if __name__ == "__main__":
    main()
