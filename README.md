# 우아무역 (wooatrade.wooahouse.com)

관세청 ‘품목별 수출입실적’(data.go.kr 15101609) 정적 사이트.

- 수집: `python scripts/fetch.py` (환경변수 DATA_GO_KR_API_KEY, 연 1회 호출씩 5회) → `data/trade.json.gz` (커밋하지 않음)
- 생성: `python scripts/build_site.py` → `_site/`
- 배포: 푸시·매월 17일/27일 스케줄 (시크릿 DATA_GO_KR_API_KEY 필요)
