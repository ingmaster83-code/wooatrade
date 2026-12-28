# -*- coding: utf-8 -*-
"""공공데이터 호출 공용. 키는 환경변수 DATA_GO_KR_API_KEY 에서만 읽고 출력하지 않는다."""
import os, time, urllib.request, urllib.parse, urllib.error

BASE = "https://apis.data.go.kr/"

def _key():
    k = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not k:
        raise SystemExit("환경변수 DATA_GO_KR_API_KEY 가 없습니다")
    return urllib.parse.unquote(k) if "%" in k else k

class LimitExceeded(Exception):
    """일일 호출 한도 초과"""

def call(path, tries=8, **params):
    key = _key()
    url = BASE + path + "?" + urllib.parse.urlencode(dict(serviceKey=key, **params))
    last = ""
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90) as r:
                body = r.read().decode("utf-8", "replace")
            if "LIMITED_NUMBER_OF_SERVICE_REQUESTS" in body:
                raise LimitExceeded(path)
            return body
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            if "PER_SECOND" in text:          # 초당 한도: 잠시 쉬고 다시
                last = "초당 한도"; time.sleep(2 * (i + 1)); continue
            if e.code == 429 or "LIMITED_NUMBER" in text:
                raise LimitExceeded(path)
            last = "HTTP %d" % e.code
        except LimitExceeded:
            raise
        except Exception as e:
            last = type(e).__name__
        time.sleep(2 * (i + 1))
    raise RuntimeError("%s 호출 실패: %s" % (path, last))
