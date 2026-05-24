from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem, QSizePolicy,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QColor, QPalette


CANVAS = "#ffffff"
SURFACE_SOFT = "#fafafa"
SURFACE_DARK = "#171717"
INK = "#000000"
BODY_COLOR = "#737373"
MUTE_COLOR = "#a3a3a3"
HAIRLINE = "#e5e5e5"
GREEN = "#27c93f"
YELLOW = "#ffbd2e"


class _SignalBridge(QObject):
    status_changed = pyqtSignal(str)
    result_ready = pyqtSignal(str, object)


class MainWindow(QWidget):
    def __init__(self, engine, config_manager):
        super().__init__()
        self.engine = engine
        self.cfg_mgr = config_manager
        self.settings_window = None

        self.bridge = _SignalBridge()
        self.bridge.status_changed.connect(self._on_status)
        self.bridge.result_ready.connect(self._on_result)

        self.engine.on_status_change = self.bridge.status_changed.emit
        self.engine.on_result = lambda text, orig: self.bridge.result_ready.emit(text, orig)

        self._init_ui()

        QTimer.singleShot(100, self.engine.start_listening)

    def _init_ui(self):
        self.setWindowTitle("SpellVoice")
        self.setMinimumSize(400, 520)
        self.setMaximumSize(480, 640)
        self.setStyleSheet(f"background-color: {CANVAS};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 24)
        layout.setSpacing(0)

        title = QLabel("SpellVoice")
        title.setFont(QFont("Nunito", 28, QFont.Weight.Medium))
        title.setStyleSheet(f"color: {INK}; border: none;")
        layout.addWidget(title)

        subtitle = QLabel("语音转文字")
        subtitle.setFont(QFont("Segoe UI", 14))
        subtitle.setStyleSheet(f"color: {BODY_COLOR}; border: none;")
        layout.addWidget(subtitle)
        layout.addSpacing(24)

        self.status_label = QLabel("● 就绪")
        self.status_label.setFont(QFont("Segoe UI", 14, QFont.Weight.Medium))
        self.status_label.setStyleSheet(f"color: {BODY_COLOR}; border: none;")
        layout.addWidget(self.status_label)
        layout.addSpacing(24)

        history_label = QLabel("识别历史")
        history_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Medium))
        history_label.setStyleSheet(f"color: {MUTE_COLOR}; border: none;")
        layout.addWidget(history_label)
        layout.addSpacing(8)

        self.history_list = QListWidget()
        self.history_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {SURFACE_SOFT};
                border: 1px solid {HAIRLINE};
                border-radius: 12px;
                padding: 8px;
                outline: none;
            }}
            QListWidget::item {{
                border: none;
                border-bottom: 1px solid {HAIRLINE};
                padding: 8px 4px;
            }}
            QListWidget::item:last-child {{
                border-bottom: none;
            }}
        """)
        self.history_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.history_list)
        layout.addSpacing(24)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.settings_btn = QPushButton("设置")
        self.settings_btn.setFixedHeight(36)
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {SURFACE_SOFT};
                color: {INK};
                border: 1px solid {HAIRLINE};
                border-radius: 9999px;
                padding: 0 20px;
                font-family: 'Segoe UI';
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: #f0f0f0;
            }}
        """)
        self.settings_btn.clicked.connect(self._open_settings)
        btn_row.addWidget(self.settings_btn)

        btn_row.addStretch()

        self.minimize_btn = QPushButton("最小化")
        self.minimize_btn.setFixedHeight(36)
        self.minimize_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.minimize_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {INK};
                color: {CANVAS};
                border: none;
                border-radius: 9999px;
                padding: 0 20px;
                font-family: 'Segoe UI';
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: #090909;
            }}
        """)
        self.minimize_btn.clicked.connect(self.hide)
        btn_row.addWidget(self.minimize_btn)

        layout.addLayout(btn_row)

    def _on_status(self, status):
        if status == "recording":
            self.status_label.setText("● 录音中")
            self.status_label.setStyleSheet(f"color: {GREEN}; border: none;")
        elif status == "recognizing":
            self.status_label.setText("● 识别中...")
            self.status_label.setStyleSheet(f"color: {YELLOW}; border: none;")
        else:
            self.status_label.setText("● 就绪")
            self.status_label.setStyleSheet(f"color: {BODY_COLOR}; border: none;")

    def _on_result(self, text, original):
        from datetime import datetime
        now = datetime.now().strftime("%H:%M:%S")

        item = QListWidgetItem()
        widget = QWidget()
        row = QHBoxLayout(widget)
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(12)

        time_label = QLabel(now)
        time_label.setFont(QFont("Consolas", 10))
        time_label.setStyleSheet(f"color: {MUTE_COLOR}; border: none;")
        time_label.setFixedWidth(60)
        row.addWidget(time_label)

        text_label = QLabel(text)
        text_label.setFont(QFont("Segoe UI", 13))
        text_label.setStyleSheet(f"color: {INK}; border: none;")
        text_label.setWordWrap(True)
        row.addWidget(text_label)

        item.setSizeHint(widget.sizeHint())
        self.history_list.insertItem(0, item)
        self.history_list.setItemWidget(item, widget)

    def _open_settings(self):
        from spellvoice.settings import SettingsWindow
        if self.settings_window is None or not self.settings_window.isVisible():
            self.settings_window = SettingsWindow(self.cfg_mgr, self.engine, parent=self)
        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def closeEvent(self, event):
        event.ignore()
        self.hide()

    def cleanup(self):
        self.engine.shutdown()
