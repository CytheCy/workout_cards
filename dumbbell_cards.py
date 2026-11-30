#!/usr/bin/env python3
"""Dumbbell Cards - a flip-card workout viewer for KDE Plasma (Qt 6 / PySide6).

Front of each card: the pictogram. Back: how to do it.
Cards cycle in order and loop forever (13 -> 1, 1 -> 13).

Keys:  Right / Down / PgDn / N  next      Left / Up / PgUp / P  previous
       Space / Enter / F        flip      Home  first card      F11  fullscreen
Mouse: click the card to flip, scroll wheel to cycle.
"""
import math
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QVariantAnimation, QEasingCurve, Signal, QSettings
from PySide6.QtGui import QPainter, QPainterPath, QPixmap, QColor, QIcon, QPalette
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLabel)

ASSETS = Path(__file__).resolve().parent / "assets"

# (name, one-paragraph explainer). Edit freely; images are assets/01.png ... in this order.
EXERCISES = [
    ("Goblet Squat",
     "Hold one dumbbell vertically against your chest with both hands, elbows pointing down. Stand with "
     "your feet a little wider than shoulder-width and toes turned out slightly. Sit your hips down and "
     "back between your legs, keeping your chest tall and heels flat, until your thighs are at least "
     "parallel to the floor. Drive through your whole foot to stand up and squeeze your glutes at the top."),
    ("Reverse Lunge",
     "Stand tall with a dumbbell in each hand, arms hanging at your sides. Step one foot straight back and "
     "lower until both knees bend to about 90 degrees, with the back knee hovering just above the floor and "
     "the front shin nearly vertical. Keep your torso upright and core braced. Push through the front heel to "
     "return to standing, then repeat on the same side or alternate legs."),
    ("Split Squat",
     "Take a long staggered stance with your front foot flat and your back heel lifted, dumbbells at your "
     "sides. Your feet stay planted for the whole set. Lower straight down until the back knee hovers just "
     "above the floor and the front thigh is about parallel, torso upright. Press through the front foot to "
     "rise without shifting forward, finish all reps, then switch legs."),
    ("Romanian Deadlift",
     "Stand holding dumbbells in front of your thighs, knees softly bent. Push your hips straight back, as "
     "if closing a car door with your backside, letting the weights slide down close to your legs while your "
     "back stays flat. Lower until you feel a strong hamstring stretch, around mid-shin. Squeeze your glutes "
     "to drive the hips forward and stand tall. This is a hinge, not a squat."),
    ("Glute Bridge",
     "Lie on your back with knees bent and feet flat on the floor, hip-width apart and close to your "
     "glutes. Rest a dumbbell across your hip crease and hold it with both hands. Drive through your heels "
     "and squeeze your glutes to lift your hips until your body forms a straight line from shoulders to "
     "knees. Pause for a second at the top, then lower with control without arching your lower back."),
    ("Floor Press",
     "Lie on your back with knees bent and feet flat, holding a dumbbell above your chest with your palm "
     "facing forward or inward. Lower the weight slowly until your upper arm lightly touches the floor, "
     "elbow about 45 degrees from your torso. Pause briefly without relaxing, then press back up until your "
     "arm is straight over your chest. Do both arms together or alternate sides."),
    ("Overhead Press",
     "Stand with a dumbbell in each hand at shoulder height, palms facing forward, glutes and abs tight "
     "and ribs pulled down. Press the weights straight up until your arms are fully extended with biceps "
     "near your ears, moving your head slightly forward once the weights pass it. Lower under control back "
     "to your shoulders. Avoid leaning back or flaring your ribs."),
    ("Lateral Raise",
     "Stand tall holding dumbbells at your sides with a slight bend in the elbows. Raise both arms out "
     "to the sides, leading with your elbows, until your hands reach shoulder height. Pause for a moment, "
     "then lower slowly over about three seconds. Choose a light weight, keep your shoulders away from your "
     "ears, and don't swing the weights up with momentum."),
    ("Arms-Out Hold",
     "Stand tall with a dumbbell in each hand and your arms extended straight out to the sides at shoulder "
     "height, forming a T. Keep a soft bend in the elbows, ribs down, and shoulders relaxed away from your "
     "ears. Hold the position for 15 to 30 seconds, breathing steadily, or lower and raise slowly for "
     "reps. Use light weights; the burn arrives quickly."),
    ("Bent-Over Row",
     "Hinge forward at the hips with a flat back and soft knees, torso roughly 45 degrees to the floor, "
     "dumbbells hanging beneath your shoulders. Pull your elbows back toward your hips, squeezing your "
     "shoulder blades together at the top. Lower slowly until your arms are straight again. Keep your neck "
     "neutral and your torso still, rather than jerking the weights up."),
    ("Bicep Curl",
     "Stand tall with a dumbbell in each hand, palms facing forward and elbows pinned to your ribs. Curl "
     "the weights up toward your shoulders, squeezing your biceps at the top without letting your elbows "
     "drift forward. Lower slowly until your arms are fully straight. Keep your torso still and avoid "
     "swinging; if you have to lean back to lift it, the weight is too heavy."),
    ("Overhead Extension",
     "Stand holding one dumbbell with both hands cupped under the top plate, arms straight overhead. Keep "
     "your upper arms close to your ears and your elbows pointing forward. Bend only at the elbows to "
     "lower the weight behind your head until you feel a deep triceps stretch, then press back up to "
     "straight arms. Keep your ribs down and core tight so your back doesn't arch."),
    ("Farmer Carry",
     "Pick up a heavy dumbbell in each hand and stand tall with shoulders back and down, core braced, and "
     "arms hanging straight at your sides. Walk with steady, controlled steps for a set distance or time, "
     "keeping the weights from swinging and your torso from leaning. Breathe normally. To finish, hinge at "
     "the hips and set the dumbbells down rather than dropping them."),
]


class Card(QWidget):
    """Paints one flip card; the flip is a horizontal squeeze through zero width."""
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.index = 0
        self.pix = QPixmap()
        self.flip = 0.0      # 0 = front, 1 = back
        self.target = 0.0
        self.fade = 1.0
        self.setCursor(Qt.PointingHandCursor)

        self.flip_anim = QVariantAnimation(self)
        self.flip_anim.setDuration(420)
        self.flip_anim.setEasingCurve(QEasingCurve.InOutCubic)
        self.flip_anim.valueChanged.connect(self._set_flip)

        self.fade_anim = QVariantAnimation(self)
        self.fade_anim.setDuration(180)
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.valueChanged.connect(self._set_fade)

    def _set_flip(self, v):
        self.flip = float(v)
        self.update()

    def _set_fade(self, v):
        self.fade = float(v)
        self.update()

    def show_card(self, index):
        self.index = index
        self.pix = QPixmap(str(ASSETS / f"{index + 1:02d}.png"))
        self.flip_anim.stop()
        self.flip = self.target = 0.0
        self.fade_anim.stop()
        self.fade_anim.start()
        self.update()

    def toggle(self):
        self.target = 0.0 if self.target >= 0.5 else 1.0
        self.flip_anim.stop()
        self.flip_anim.setStartValue(self.flip)
        self.flip_anim.setEndValue(self.target)
        self.flip_anim.start()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _):
        name, text = EXERCISES[self.index]
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform
                         | QPainter.TextAntialiasing)
        p.setOpacity(self.fade)
        w, h = self.width(), self.height()
        ch = max(60.0, min(h - 32.0, (w - 32.0) / 1.5))
        cw = ch * 1.5
        squeeze = abs(math.cos(math.pi * self.flip))
        p.translate(w / 2, h / 2)
        p.scale(max(squeeze, 0.002), 1 - 0.05 * (1 - squeeze))
        r = QRectF(-cw / 2, -ch / 2, cw, ch)
        radius = ch * 0.04
        accent = self.palette().color(QPalette.Highlight)
        on_accent = QColor("white") if accent.lightness() < 150 else QColor("black")
        back = self.flip > 0.5

        # soft shadow
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 14))
        for i in range(7):
            p.drawRoundedRect(r.adjusted(-i, -i, i, i).translated(0, 5 + i * 0.5),
                              radius + i, radius + i)

        # card body
        p.setPen(QColor("#c4c4c4"))
        p.setBrush(QColor("#fbfbf9" if back else "#ffffff"))
        p.drawRoundedRect(r, radius, radius)

        font = self.font()
        font.setBold(True)

        if not back:
            area = r.adjusted(ch * 0.05, ch * 0.06, -ch * 0.05, -ch * 0.21)
            if not self.pix.isNull():
                s = min(area.width() / self.pix.width(), area.height() / self.pix.height())
                tw, th = self.pix.width() * s, self.pix.height() * s
                target = QRectF(area.center().x() - tw / 2, area.center().y() - th / 2, tw, th)
                p.drawPixmap(target, self.pix, QRectF(self.pix.rect()))
            # number badge
            d = ch * 0.1
            badge = QRectF(r.left() + ch * 0.04, r.top() + ch * 0.04, d, d)
            p.setPen(Qt.NoPen)
            p.setBrush(accent)
            p.drawEllipse(badge)
            font.setPixelSize(int(d * 0.55))
            p.setFont(font)
            p.setPen(on_accent)
            p.drawText(badge, Qt.AlignCenter, str(self.index + 1))
            # name
            font.setPixelSize(int(ch * 0.078))
            p.setFont(font)
            p.setPen(QColor("#141414"))
            p.drawText(QRectF(r.left(), r.bottom() - ch * 0.19, cw, ch * 0.15),
                       Qt.AlignCenter, name.upper())
        else:
            # accent header band, clipped to the card's rounded corners
            p.save()
            path = QPainterPath()
            path.addRoundedRect(r, radius, radius)
            p.setClipPath(path)
            p.fillRect(QRectF(r.left(), r.top(), cw, ch * 0.2), accent)
            p.restore()
            font.setPixelSize(int(ch * 0.07))
            p.setFont(font)
            p.setPen(on_accent)
            p.drawText(QRectF(r.left() + ch * 0.07, r.top(), cw - ch * 0.14, ch * 0.2),
                       Qt.AlignVCenter | Qt.AlignLeft, f"{self.index + 1}.  {name}")
            # body text, shrunk until it fits
            body = QRectF(r.left() + ch * 0.07, r.top() + ch * 0.25, cw - ch * 0.14, ch * 0.69)
            flags = Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignVCenter
            font.setBold(False)
            px = int(ch * 0.062)
            while px > 9:
                font.setPixelSize(px)
                p.setFont(font)
                if p.fontMetrics().boundingRect(body.toRect(), flags, text).height() <= body.height():
                    break
                px -= 1
            p.setPen(QColor("#1c1c1c"))
            p.drawText(body, flags, text)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dumbbell Cards")
        self.resize(920, 680)
        self.setMinimumSize(560, 440)
        self.settings = QSettings("Dumbbell Cards", "Dumbbell Cards")
        try:
            self.i = int(self.settings.value("last_card", 0))
        except (TypeError, ValueError):
            self.i = 0
        if not 0 <= self.i < len(EXERCISES):
            self.i = 0
        self._wheel = 0

        self.card = Card()
        self.card.clicked.connect(self.card.toggle)
        self.info = QLabel()
        self.info.setAlignment(Qt.AlignCenter)

        def button(text, icon, slot):
            b = QPushButton(QIcon.fromTheme(icon), text)
            b.setMinimumHeight(40)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(slot)
            return b

        prev = button("Previous", "go-previous", lambda: self.go(-1))
        flip = button("Flip", "object-flip-horizontal", self.card.toggle)
        nxt = button("Next", "go-next", lambda: self.go(1))
        nxt.setLayoutDirection(Qt.RightToLeft)  # icon on the right
        prev.setToolTip("Previous card (Left)")
        flip.setToolTip("Flip card (Space)")
        nxt.setToolTip("Next card (Right)")

        row = QHBoxLayout()
        row.addWidget(prev)
        row.addStretch(1)
        row.addWidget(flip)
        row.addStretch(1)
        row.addWidget(nxt)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 16)
        lay.setSpacing(8)
        lay.addWidget(self.info)
        lay.addWidget(self.card, 1)
        lay.addLayout(row)
        self.show_current()

    def closeEvent(self, event):
        self.settings.setValue("last_card", self.i)
        self.settings.sync()
        super().closeEvent(event)

    def show_current(self):
        self.card.show_card(self.i)
        self.info.setText(f"{self.i + 1} / {len(EXERCISES)}    \u00b7    "
                          "Space flips    \u00b7    \u2190 \u2192 cycle")

    def go(self, d):
        self.i = (self.i + d) % len(EXERCISES)  # loops both directions
        self.show_current()

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Right, Qt.Key_Down, Qt.Key_PageDown, Qt.Key_N):
            self.go(1)
        elif k in (Qt.Key_Left, Qt.Key_Up, Qt.Key_PageUp, Qt.Key_P):
            self.go(-1)
        elif k in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_F):
            self.card.toggle()
        elif k == Qt.Key_Home:
            self.i = 0
            self.show_current()
        elif k == Qt.Key_F11:
            self.showNormal() if self.isFullScreen() else self.showFullScreen()
        elif k == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
        else:
            super().keyPressEvent(e)

    def wheelEvent(self, e):
        self._wheel += e.angleDelta().y()
        if abs(self._wheel) >= 120:
            self.go(-1 if self._wheel > 0 else 1)
            self._wheel = 0


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Dumbbell Cards")
    app.setDesktopFileName("dumbbell-cards")
    win = Window()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
