from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QTextEdit, QScrollArea,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


CANVAS = "#ffffff"
SURFACE_SOFT = "#fafafa"
INK = "#000000"
BODY_COLOR = "#737373"
MUTE_COLOR = "#a3a3a3"
HAIRLINE = "#e5e5e5"


def _input_style():
    return f"""
        QLineEdit, QTextEdit {{
            background-color: {SURFACE_SOFT};
            color: {INK};
            border: 1px solid {HAIRLINE};
            border-radius: 9999px;
            padding: 8px 16px;
            font-family: 'Segoe UI';
            font-size: 14px;
        }}
        QLineEdit:focus, QTextEdit:focus {{
            border: 1px solid {INK};
        }}
    """


def _textarea_style():
    return f"""
        QTextEdit {{
            background-color: {SURFACE_SOFT};
            color: {INK};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 12px 16px;
            font-family: 'Segoe UI';
            font-size: 14px;
        }}
        QTextEdit:focus {{
            border: 1px solid {INK};
        }}
    """


def _label_style():
    return f"color: {INK}; font-family: 'Segoe UI'; font-size: 14px; font-weight: 500; border: none;"


def _desc_style():
    return f"color: {MUTE_COLOR}; font-family: 'Segoe UI'; font-size: 12px; border: none;"


class SettingsWindow(QWidget):
    def __init__(self, config_manager, engine, parent=None):
        super().__init__(parent)
        self.cfg_mgr = config_manager
        self.engine = engine
        self.setWindowTitle("设置")
        self.setMinimumSize(440, 560)
        self.setMaximumSize(520, 700)
        self.setStyleSheet(f"background-color: {CANVAS};")

        self._load_config()
        self._init_ui()

    def _load_config(self):
        self.cfg = self.cfg_mgr.load()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(0)

        header_row = QHBoxLayout()
        title = QLabel("设置")
        title.setFont(QFont("Nunito", 22, QFont.Weight.Medium))
        title.setStyleSheet(f"color: {INK}; border: none;")
        header_row.addWidget(title)
        header_row.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {MUTE_COLOR};
                border: none;
                border-radius: 16px;
                font-size: 18px;
            }}
            QPushButton:hover {{
                background-color: {SURFACE_SOFT};
                color: {INK};
            }}
        """)
        close_btn.clicked.connect(self.close)
        header_row.addWidget(close_btn)
        layout.addLayout(header_row)
        layout.addSpacing(24)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"QScrollArea {{ border: none; background: {CANVAS}; }}")
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(20)
        scroll_layout.setContentsMargins(0, 0, 8, 0)

        api_label = QLabel("API Key")
        api_label.setStyleSheet(_label_style())
        scroll_layout.addWidget(api_label)
        self.api_input = QLineEdit(self.cfg.get("api_key", ""))
        self.api_input.setStyleSheet(_input_style())
        self.api_input.setEchoMode(QLineEdit.EchoMode.Password)
        scroll_layout.addWidget(self.api_input)
        scroll_layout.addSpacing(4)

        record_label = QLabel("录音键")
        record_label.setStyleSheet(_label_style())
        scroll_layout.addWidget(record_label)
        self.record_key_input = QLineEdit(self.cfg.get("record_key", "v"))
        self.record_key_input.setStyleSheet(_input_style())
        self.record_key_input.setMaximumWidth(200)
        scroll_layout.addWidget(self.record_key_input)
        scroll_layout.addSpacing(4)

        auto_label = QLabel("自动输入到游戏")
        auto_label.setStyleSheet(_label_style())
        scroll_layout.addWidget(auto_label)
        auto_desc = QLabel("识别成功后自动按 Enter 输入并发送")
        auto_desc.setStyleSheet(_desc_style())
        scroll_layout.addWidget(auto_desc)
        self.auto_type_btn = QPushButton("已开启" if self.cfg.get("auto_type_in_game", False) else "已关闭")
        self.auto_type_btn.setFixedHeight(36)
        self.auto_type_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.auto_type_on = self.cfg.get("auto_type_in_game", False)
        self._update_auto_type_btn()
        self.auto_type_btn.clicked.connect(self._toggle_auto_type)
        scroll_layout.addWidget(self.auto_type_btn)
        scroll_layout.addSpacing(4)

        hotwords_label = QLabel("热词列表")
        hotwords_label.setStyleSheet(_label_style())
        scroll_layout.addWidget(hotwords_label)
        hotwords_desc = QLabel("每行一个，用于提升游戏术语识别准确率")
        hotwords_desc.setStyleSheet(_desc_style())
        scroll_layout.addWidget(hotwords_desc)
        self.hotwords_input = QTextEdit("\n".join(self.cfg.get("hotwords", [])))
        self.hotwords_input.setStyleSheet(_textarea_style())
        self.hotwords_input.setMinimumHeight(120)
        self.hotwords_input.setMaximumHeight(200)
        scroll_layout.addWidget(self.hotwords_input)
        scroll_layout.addSpacing(4)

        profane_label = QLabel("脏话替换表")
        profane_label.setStyleSheet(_label_style())
        scroll_layout.addWidget(profane_label)
        profane_desc = QLabel("格式: 脏话=替换词，每行一个")
        profane_desc.setStyleSheet(_desc_style())
        scroll_layout.addWidget(profane_desc)
        profane_lines = [f"{k}={v}" for k, v in self.cfg.get("profane_map", {}).items()]
        self.profane_input = QTextEdit("\n".join(profane_lines))
        self.profane_input.setStyleSheet(_textarea_style())
        self.profane_input.setMinimumHeight(120)
        self.profane_input.setMaximumHeight(200)
        scroll_layout.addWidget(self.profane_input)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        layout.addSpacing(24)

        save_btn = QPushButton("保存")
        save_btn.setFixedHeight(40)
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {INK};
                color: {CANVAS};
                border: none;
                border-radius: 9999px;
                font-family: 'Segoe UI';
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: #090909;
            }}
        """)
        save_btn.clicked.connect(self._save)
        layout.addWidget(save_btn)

    def _toggle_auto_type(self):
        self.auto_type_on = not self.auto_type_on
        self._update_auto_type_btn()

    def _update_auto_type_btn(self):
        if self.auto_type_on:
            self.auto_type_btn.setText("已开启")
            self.auto_type_btn.setStyleSheet(f"""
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
        else:
            self.auto_type_btn.setText("已关闭")
            self.auto_type_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {SURFACE_SOFT};
                    color: {BODY_COLOR};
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

    def _save(self):
        cfg = self.cfg.copy()
        cfg["api_key"] = self.api_input.text().strip()
        cfg["record_key"] = self.record_key_input.text().strip() or "v"
        cfg["auto_type_in_game"] = self.auto_type_on

        hotwords_text = self.hotwords_input.toPlainText().strip()
        cfg["hotwords"] = [w.strip() for w in hotwords_text.split("\n") if w.strip()]

        profane_text = self.profane_input.toPlainText().strip()
        profane_map = {}
        for line in profane_text.split("\n"):
            line = line.strip()
            if "=" in line:
                parts = line.split("=", 1)
                profane_map[parts[0].strip()] = parts[1].strip()
        cfg["profane_map"] = profane_map

        self.cfg_mgr.save(cfg)
        self.engine.reload_config(cfg)
        self.close()

    def closeEvent(self, event):
        self.setParent(None)
        event.accept()
