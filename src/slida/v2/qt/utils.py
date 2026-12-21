from typing import TYPE_CHECKING

from PySide6.QtCore import QEasingCurve, QPointF


if TYPE_CHECKING:
    from PySide6.QtCore import QRect, QRectF, QSize, QSizeF


def in_back_delayed_curve(delay: float = 0.25, overshoot: float = 1.7):
    def easing(progress: float):
        s = overshoot
        t = max(0, progress * (1 + delay) - delay)
        result = (s + 1) * pow(t, 3) - s * pow(t, 2)
        print(f"easing, progress={progress}, t={t}, result={result}")
        return result

    curve = QEasingCurve()
    curve.setCustomType(easing)
    return curve


def out_back_delayed_curve(delay: float = 0.25, overshoot: float = 1.7):
    def easing(progress: float):
        s = overshoot
        t = max(0, progress * (1 + delay) - delay)
        return 1 - ((s + 1) * pow(1 - t, 3) - s * pow(1 - t, 2))

    curve = QEasingCurve()
    curve.setCustomType(easing)
    return curve


def nice_easing_curve():
    curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
    curve.addCubicBezierSegment(QPointF(0.25, 0.1), QPointF(0.5, 0.8), QPointF(1.0, 1.0))
    return curve


def get_ratio(obj: QRect | QRectF | QSize | QSizeF) -> float:
    if height := obj.height():
        return obj.width() / height
    return 0
