import sys, html, threading, tomllib
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QPoint, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPen, QPolygon
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout,
                             QTextBrowser, QLineEdit)
from google import genai
from google.genai import types
from PyQt6.QtWidgets import QInputDialog
app = QApplication(sys.argv)

folder = Path(__file__).parent
key_file = folder / "my_key.txt"
if not key_file.exists():
    key, ok = QInputDialog.getText(
        None, "Momo", "Paste your Gemini API key:", QLineEdit.EchoMode.Password)
    if not ok or not key.strip():
        sys.exit()
    key_file.write_text(key.strip())
client = genai.Client(api_key=key_file.read_text())
notes_file = folder / "notes.md"
notes = notes_file.read_text() if notes_file.exists() else ""
chat = client.chats.create(
    model="gemini-3.5-flash-lite",
    config=types.GenerateContentConfig(
        system_instruction="You are Momo, a cute study cat. Reply in short, "
        "simple plain text. Kindly correct mistakes.\n\nNOTES:\n" + notes
    ),
)


class ChatWindow(QWidget):
    answered = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Chat with Momo")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.resize(300, 380)
        self.setStyleSheet(
            "QWidget { background: #fff4f7; color: #4a2b35; font-size: 14px; }"
            "QTextBrowser, QLineEdit { background: white; padding: 8px;"
            "border: 2px solid #ffc2d4; border-radius: 12px; }"
        )
        self.history = QTextBrowser()
        self.box = QLineEdit()
        self.box.setPlaceholderText("Ask me anything...")
        self.box.returnPressed.connect(self.send)
        self.answered.connect(self.show_reply)
        layout = QVBoxLayout(self)
        layout.addWidget(self.history)
        layout.addWidget(self.box)

    def add(self, who, text):
        safe = html.escape(text).replace("\n", "<br>")
        self.history.append(f"<p><b>{who}:</b> {safe}</p>")

    def send(self):
        question = self.box.text().strip()
        if not question:
            return
        self.add("You", question)
        self.box.clear()
        self.box.setEnabled(False)
        threading.Thread(target=self.ask, args=(question,), daemon=True).start()

    def ask(self, question):
        try:
            self.answered.emit(chat.send_message(question).text or "Meow?")
        except Exception as error:
            self.answered.emit("Something went wrong: " + str(error))

    def show_reply(self, text):
        self.add("Momo", text)
        self.box.setEnabled(True)
        self.box.setFocus()


class Momo(QWidget):
    def __init__(self):
        super().__init__()
        self.resize(150, 150)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowStaysOnTopHint
                            | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.chat_window = ChatWindow()
        self.blinking = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.blink)
        self.timer.start(3000)

    def blink(self):
        self.blinking = True
        self.update()
        QTimer.singleShot(180, self.open_eyes)

    def open_eyes(self):
        self.blinking = False
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        orange, pink = QColor("#ffb866"), QColor("#ff9eb5")
        dark = QColor("#4a2b35")

        def triangle(color, *n):
            p.setBrush(color)
            p.drawPolygon(QPolygon([QPoint(n[0], n[1]), QPoint(n[2], n[3]),
                                    QPoint(n[4], n[5])]))

        p.setPen(Qt.PenStyle.NoPen)
        triangle(orange, 24, 72, 32, 10, 72, 40)     # ears
        triangle(orange, 126, 72, 118, 10, 78, 40)
        triangle(pink, 33, 55, 37, 24, 59, 40)
        triangle(pink, 117, 55, 113, 24, 91, 40)
        p.setBrush(orange)
        p.drawEllipse(18, 30, 114, 102)              # head
        p.setBrush(pink)
        p.drawEllipse(30, 90, 18, 11)                # cheeks
        p.drawEllipse(102, 90, 18, 11)
        triangle(pink, 70, 90, 80, 90, 75, 96)       # nose

        for x in (48, 87):                           # eyes
            if self.blinking:
                p.setPen(QPen(dark, 3))
                p.drawLine(x, 77, x + 15, 77)
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(dark)
                p.drawEllipse(x, 66, 15, 20)
                p.setBrush(QColor("white"))
                p.drawEllipse(x + 7, 69, 6, 6)

        p.setPen(QPen(dark, 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(65, 91, 10, 12, 180 * 16, 180 * 16)  # mouth
        p.drawArc(75, 91, 10, 12, 180 * 16, 180 * 16)
        for y1, y2 in ((88, 82), (96, 100)):           # whiskers
            p.drawLine(34, y1, 6, y2)
            p.drawLine(116, y1, 144, y2)

    def mousePressEvent(self, event):
        self.start = event.globalPosition().toPoint()
        self.offset = self.start - self.pos()
        self.dragged = False

    def mouseMoveEvent(self, event):
        now = event.globalPosition().toPoint()
        if (now - self.start).manhattanLength() > 5:
            self.dragged = True
            self.move(now - self.offset)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self.dragged:
            return
        if self.chat_window.isVisible():
            self.chat_window.hide()
        else:
            self.chat_window.move(max(0, self.x() - 310), max(30, self.y() - 200))
            self.chat_window.show()
            self.chat_window.box.setFocus()

    def contextMenuEvent(self, event):
        QApplication.quit()


app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
momo = Momo()
momo.show()
sys.exit(app.exec())