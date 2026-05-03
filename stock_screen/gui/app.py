from __future__ import annotations

import traceback
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QSpinBox,
    QCheckBox,
)

from stock_screen.config import load_config
from stock_screen.kiwoom.client import KiwoomRestClient
from stock_screen.kiwoom.market import KiwoomMarketDataService
from stock_screen.indicators.technical import add_technical_indicators
from stock_screen.engine.screener import StockScreener


class Worker(QThread):
    done = Signal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self) -> None:
        try:
            self.done.emit(self.fn())
        except Exception:
            self.done.emit(traceback.format_exc())


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Kiwoom REST Screen MVP")
        self.resize(1000, 720)
        self.worker: Worker | None = None

        root = QWidget()
        layout = QVBoxLayout(root)

        row1 = QHBoxLayout()
        self.config_path = QLineEdit("config.yaml")
        self.code = QLineEdit("005930")
        self.days = QSpinBox()
        self.days.setRange(20, 1000)
        self.days.setValue(300)
        self.indicators = QCheckBox("Indicators")
        self.indicators.setChecked(True)
        row1.addWidget(QLabel("Config"))
        row1.addWidget(self.config_path)
        row1.addWidget(QLabel("Code"))
        row1.addWidget(self.code)
        row1.addWidget(QLabel("Days"))
        row1.addWidget(self.days)
        row1.addWidget(self.indicators)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.where = QLineEdit("ma20 > ma224 and high_52w")
        row2.addWidget(QLabel("Where"))
        row2.addWidget(self.where)
        layout.addLayout(row2)

        row3 = QHBoxLayout()
        self.btn_auth = QPushButton("Auth Test")
        self.btn_daily = QPushButton("Fetch Daily")
        self.btn_check = QPushButton("Check Condition")
        row3.addWidget(self.btn_auth)
        row3.addWidget(self.btn_daily)
        row3.addWidget(self.btn_check)
        layout.addLayout(row3)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setLineWrapMode(QTextEdit.NoWrap)
        layout.addWidget(self.output)

        self.setCentralWidget(root)
        self.btn_auth.clicked.connect(self.auth_test)
        self.btn_daily.clicked.connect(self.fetch_daily)
        self.btn_check.clicked.connect(self.check_condition)

    def _services(self):
        cfg = load_config(self.config_path.text().strip())
        client = KiwoomRestClient(cfg.kiwoom)
        market = KiwoomMarketDataService(client)
        return cfg, client, market

    def _run(self, fn) -> None:
        self.output.setPlainText("Running...\n")
        self.worker = Worker(fn)
        self.worker.done.connect(self.output.setPlainText)
        self.worker.start()

    def auth_test(self) -> None:
        def task() -> str:
            cfg, client, _ = self._services()
            token = client.issue_token(force=True)
            return f"OK\nmode={cfg.kiwoom.mode}\nexpires_dt={token.expires_dt}\ncache={cfg.kiwoom.token_cache_path}"
        self._run(task)

    def fetch_daily(self) -> None:
        def task() -> str:
            cfg, _, market = self._services()
            df = market.get_daily_chart(self.code.text().strip(), base_dt=cfg.market.base_date, adjusted_price=cfg.market.adjusted_price, days=self.days.value())
            if self.indicators.isChecked():
                df = add_technical_indicators(df)
            if df.empty:
                return "No rows."
            cols = [c for c in ["date", "open", "high", "low", "close", "volume", "ma20", "ma224", "high_52w"] if c in df.columns]
            return df[cols].tail(30).to_string(index=False)
        self._run(task)

    def check_condition(self) -> None:
        def task() -> str:
            cfg, _, market = self._services()
            screener = StockScreener(market)
            res = screener.check_code(self.code.text().strip(), self.where.text().strip(), base_dt=cfg.market.base_date, adjusted_price=cfg.market.adjusted_price, days=self.days.value())
            lines = [f"code: {res.code}", f"passed: {res.passed}"]
            if res.error:
                lines.append(f"error: {res.error}")
            else:
                for k in ["date", "close", "ma20", "ma224", "high_52w", "high_52w_price", "volume_ratio_20", "return_20d"]:
                    if k in res.values:
                        lines.append(f"{k}: {res.values[k]}")
            return "\n".join(lines)
        self._run(task)


def main() -> None:
    app = QApplication([])
    win = MainWindow()
    win.show()
    raise SystemExit(app.exec())


if __name__ == "__main__":
    main()
