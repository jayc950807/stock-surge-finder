# Stock Surge Finder

미국 주식시장에서 **하루 만에 주가가 100% 이상 상승**한 모든 사례를 찾는 프로젝트입니다.

## 분석 조건

- **기간**: 2021년 1월 1일 ~ 2026년 4월 18일
- **대상**: 미국 주식시장 (NYSE, NASDAQ, AMEX) 전체 종목
- **기준**: 전일 종가 대비 당일 종가 상승률 ≥ 100%
- **집계**: 동일 티커의 반복 발생도 각각 독립 이벤트로 카운트

## 실행 방법

### 1. 환경 준비

```bash
# 저장소 클론
git clone https://github.com/YOUR_USERNAME/stock-surge-finder.git
cd stock-surge-finder

# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate        # Mac/Linux
# venv\Scripts\activate         # Windows

# 라이브러리 설치
pip install -r requirements.txt
```

### 2. 실행 (순서대로)

```bash
# Step 1: 티커 목록 수집 (약 1분)
python step1_get_tickers.py

# Step 2: 주가 데이터 다운로드 (2~6시간 소요)
python step2_download_prices.py

# Step 3: 100%+ 급등 이벤트 분석 (약 5분)
python step3_find_surges.py
```

### 3. 결과 확인

- `data/surge_events.csv` — 전체 이벤트 목록 (티커, 날짜, 상승률)
- `data/summary.txt` — 요약 보고서

## 주의사항

- Step 2(주가 다운로드)는 시간이 오래 걸립니다. 중간에 중단해도 이어받기가 가능합니다.
- `data/prices/` 폴더는 용량이 크므로 `.gitignore`에 포함되어 GitHub에 올라가지 않습니다.
- 최종 결과 파일(`surge_events.csv`, `summary.txt`)은 GitHub에 올라갑니다.

## 프로젝트 구조

```
stock-surge-finder/
├── README.md                  # 이 파일
├── requirements.txt           # 필요한 Python 라이브러리
├── .gitignore                 # Git 제외 파일 목록
├── step1_get_tickers.py       # 티커 목록 수집
├── step2_download_prices.py   # 주가 데이터 다운로드
├── step3_find_surges.py       # 급등 이벤트 분석
└── data/                      # 데이터 폴더 (실행 후 생성)
    ├── tickers.csv            # 티커 목록
    ├── surge_events.csv       # 최종 결과
    └── summary.txt            # 요약 보고서
```
