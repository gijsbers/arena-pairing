"""Visual-only application messages, without native message-box sounds."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                               QDialogButtonBox, QStyle)
from i18n import tr


class SilentMessage(QDialog):
    def __init__(self, parent, title, text, icon=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        root = QVBoxLayout(self)
        row = QHBoxLayout(); root.addLayout(row)
        if icon is not None:
            picture = QLabel(self)
            picture.setPixmap(self.style().standardIcon(icon).pixmap(32, 32))
            row.addWidget(picture, 0, Qt.AlignmentFlag.AlignTop)
        self.message = QLabel(text, self)
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.message.setWordWrap(True)
        self.message.setMinimumWidth(min(360, max(180, self.message.fontMetrics().horizontalAdvance(text))))
        self.message.setMaximumWidth(560)
        row.addWidget(self.message, 1)
        self.buttons = QDialogButtonBox(self)
        root.addWidget(self.buttons)
        self.choice = None

    def add_choice(self, text, role, value):
        button = self.buttons.addButton(text, role)
        button.clicked.connect(lambda checked=False: self.choose(value))
        return button

    def choose(self, value):
        self.choice = value
        self.accept()

    def ask(self, default, dismissed):
        default.setDefault(True); default.setFocus()
        self.exec()
        return dismissed if self.choice is None else self.choice

    @classmethod
    def notice(cls, parent, title, text, *, warning=False):
        icon = QStyle.StandardPixmap.SP_MessageBoxWarning if warning else QStyle.StandardPixmap.SP_MessageBoxInformation
        d = cls(parent, title, text, icon)
        ok = d.add_choice('OK', QDialogButtonBox.ButtonRole.AcceptRole, True)
        try: d.ask(ok, False)
        finally: d.deleteLater()

    @classmethod
    def warning(cls, parent, title, text):
        cls.notice(parent, title, text, warning=True)

    @classmethod
    def information(cls, parent, title, text):
        cls.notice(parent, title, text)

    @classmethod
    def question(cls, parent, title, text):
        d = cls(parent, title, text, QStyle.StandardPixmap.SP_MessageBoxQuestion)
        d.add_choice(tr('Ja'), QDialogButtonBox.ButtonRole.YesRole, True)
        no = d.add_choice(tr('Nee'), QDialogButtonBox.ButtonRole.NoRole, False)
        try: return d.ask(no, False)
        finally: d.deleteLater()
