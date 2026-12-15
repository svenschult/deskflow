from collections.abc import Callable
from typing import Any

from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QObject,
    QPropertyAnimation,
    QVariantAnimation,
    Signal,
)
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

FAST = 140
HOVER_DELAY = 160
NOTICE_DURATION = 4200
STANDARD = 200
SLOW = 260


class Motion(QObject):
    enabled_changed = Signal(bool)

    def __init__(self, parent: QObject | None = None, enabled: bool = True) -> None:
        super().__init__(parent)
        self.enabled = enabled
        self._running: dict[tuple[QObject, str], QVariantAnimation] = {}

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        if not enabled:
            for animation in list(self._running.values()):
                if animation.state() == QAbstractAnimation.State.Running:
                    animation.setCurrentTime(animation.duration())
        self.enabled_changed.emit(enabled)

    def cancel(self, target: QObject, name: str) -> None:
        animation = self._running.pop((target, name), None)
        if animation is not None:
            animation.stop()
            animation.deleteLater()

    def _start(
        self,
        target: QObject,
        name: str,
        animation: QVariantAnimation,
        duration: int,
        done: Callable[[], None] | None,
    ) -> None:
        self.cancel(target, name)
        key = (target, name)
        self._running[key] = animation

        def forget() -> None:
            if self._running.get(key) is animation:
                self._running.pop(key, None)

        def finish() -> None:
            forget()
            animation.deleteLater()
            if done is not None:
                done()

        animation.setDuration(duration)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.destroyed.connect(forget)
        animation.finished.connect(finish)
        animation.start()

    def value(
        self,
        target: QObject,
        name: str,
        start: Any,
        end: Any,
        setter: Callable[[Any], None],
        duration: int = STANDARD,
    ) -> None:
        if not self.enabled or start == end:
            self.cancel(target, name)
            setter(end)
            return
        animation = QVariantAnimation(target)
        animation.setStartValue(start)
        animation.setEndValue(end)
        animation.valueChanged.connect(setter)
        self._start(target, name, animation, duration, None)

    def property(
        self,
        target: QObject,
        name: str,
        start: Any,
        end: Any,
        duration: int = STANDARD,
        done: Callable[[], None] | None = None,
    ) -> None:
        if not self.enabled or start == end:
            self.cancel(target, name)
            target.setProperty(name, end)
            if done is not None:
                done()
            return
        animation = QPropertyAnimation(target, name.encode(), target)
        animation.setStartValue(start)
        animation.setEndValue(end)
        self._start(target, name, animation, duration, done)

    def fade_in(self, widget: QWidget) -> None:
        if not self.enabled or not widget.isVisible():
            return
        previous = widget.graphicsEffect()
        if previous is not None:
            self.cancel(previous, "opacity")
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(0.35)
        widget.setGraphicsEffect(effect)
        self.property(
            effect,
            "opacity",
            0.35,
            1.0,
            done=lambda: widget.setGraphicsEffect(None),
        )
