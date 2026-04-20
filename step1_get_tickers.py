"""
Step 1: 미국 주식시장(NYSE, NASDAQ, AMEX)의 전체 티커 목록을 수집합니다.
데이터 출처: SEC EDGAR (미국 증권거래위원회 공식 데이터)
"""

import requests
import pandas as pd
import json
import os
import time


def get_tickers_from_sec():
    """SEC EDGAR에서 전체 상장 기업 티커 목록을 가져옵니다."""
    print("SEC EDGAR에서 티커 목록을 다운로드 중...")

    url = "https://www.sec.gov/files/company_tickers.json"
    headers = {"User-Agent": "StockSurgeFinder/1.0 (research@example.com)"}

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    data = response.json()
    tickers = []

    for key, item in data.items():
        ticker = item.get("ticker", "")
        name = item.get("title", "")
        if ticker:
            tickers.append({"ticker": ticker, "company_name": name})

    df = pd.DataFrame(tickers)
    df = df.drop_duplicates(subset=["ticker"])
    df = df.sort_values("ticker").reset_index(drop=True)

    return df


def get_additional_tickers_from_nasdaq():
    """NASDAQ API에서 추가 티커를 가져옵니다 (보완용)."""
    print("NASDAQ API에서 추가 티커 목록을 다운로드 중...")

    all_tickers = []

    for exchange in ["NYSE", "NASDAQ", "AMEX"]:
        url = f"https://api.nasdaq.com/api/screener/stocks?tableType=most_active&exchange={exchange}&limit=0"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        }

        try:
            response = requests.get(url, headers=headers, timeout=30)
            if response.status_code == 200:
                data = response.json()
                rows = data.get("data", {}).get("table", {}).get("rows", [])
                for row in rows:
                    ticker = row.get("symbol", "")
                    name = row.get("name", "")
                    if ticker:
                        all_tickers.append(
                            {
                                "ticker": ticker,
                                "company_name": name,
                                "exchange": exchange,
                            }
                        )
            time.sleep(1)
        except Exception as e:
            print(f"  {exchange} 다운로드 실패 (무시하고 진행): {e}")

    if all_tickers:
        return pd.DataFrame(all_tickers)
    return pd.DataFrame(columns=["ticker", "company_name", "exchange"])


def main():
    # SEC에서 기본 티커 목록 가져오기
    sec_df = get_tickers_from_sec()
    print(f"  SEC에서 {len(sec_df)}개 티커 수집 완료")

    # NASDAQ에서 추가 티커 가져오기 (선택적)
    nasdaq_df = get_additional_tickers_from_nasdaq()
    if len(nasdaq_df) > 0:
        print(f"  NASDAQ에서 {len(nasdaq_df)}개 추가 티커 수집 완료")

    # 합치기
    if len(nasdaq_df) > 0:
        combined = pd.concat(
            [
                sec_df[["ticker", "company_name"]],
                nasdaq_df[["ticker", "company_name"]],
            ]
        )
    else:
        combined = sec_df[["ticker", "company_name"]]

    combined = combined.drop_duplicates(subset=["ticker"])
    combined = combined.sort_values("ticker").reset_index(drop=True)

    # 특수문자 포함 티커 필터링 (보통주만)
    # '/'나 '^' 같은 특수문자가 포함된 티커는 우선주/워런트 등이므로 제외
    mask = combined["ticker"].str.match(r"^[A-Z]{1,5}$")
    combined = combined[mask].reset_index(drop=True)

    # data 폴더 생성
    os.makedirs("data", exist_ok=True)

    # 저장
    combined.to_csv("data/tickers.csv", index=False)
    print(f"\n총 {len(combined)}개 티커를 data/tickers.csv에 저장했습니다.")
    print("샘플:")
    print(combined.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
