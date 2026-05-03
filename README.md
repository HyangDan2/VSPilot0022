# Kiwoom REST Stock Screen MVP

키움 REST API 문서 기반의 **조회 전용** CLI + PySide6 GUI 초안입니다.

- `config.yaml`에 로그인 정보를 넣습니다.
- `config.yaml`은 `.gitignore`에 포함되어 Git 추적되지 않습니다.
- 주문 API는 포함하지 않았고, `safety.enable_order: false`가 기본입니다.

## 1. 설치

```bash
pip install -r requirements.txt
```

## 2. 설정

```bash
cp config.example.yaml config.yaml
```

`config.yaml` 수정:

```yaml
kiwoom:
  mode: "real"
  appkey: "발급받은_APP_KEY"
  secretkey: "발급받은_SECRET_KEY"
```

## 3. CLI 실행

토큰 발급:

```bash
python -m stock_screen.cli auth
```

삼성전자 일봉 조회:

```bash
python -m stock_screen.cli daily --code 005930 --days 260
```

기술지표 계산:

```bash
python -m stock_screen.cli daily --code 005930 --days 300 --indicators
```

단일 종목 조건 테스트:

```bash
python -m stock_screen.cli check --code 005930 --where "ma20 > ma224 and high_52w"
```

여러 종목 스크리닝:

```bash
python -m stock_screen.cli screen --codes 005930,000660,035420 --where "ma20 > ma224 and high_52w" --limit 30
```

키움 영웅문 조건검색 목록 조회(WebSocket API):

```bash
python -m stock_screen.cli conditions
```

## 4. GUI 실행

```bash
python -m stock_screen.gui.app
```

## 구현 API

문서 기준:

- `au10001` 접근토큰 발급: `POST /oauth2/token`
- `ka10081` 주식일봉차트조회요청: `POST /api/dostk/chart`
- `ka10171` 조건검색 목록조회: WebSocket `/api/dostk/websocket`
- `ka10172` 조건검색 요청 일반: WebSocket `/api/dostk/websocket`

## 주의

키움 조건검색 API는 문서상 `wss://api.kiwoom.com:10000` WebSocket 기반입니다. 이 MVP는 `websocket-client`가 설치되어 있을 때만 조건검색 CLI를 사용할 수 있게 설계했습니다.

```bash
pip install websocket-client
```
