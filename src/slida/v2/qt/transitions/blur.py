from PySide6.QtWidgets import QGraphicsBlurEffect

from slida.v2.qt.transitions.base import BaseEffectTransition


class BlurTransition(BaseEffectTransition[QGraphicsBlurEffect]):
    effect_type = QGraphicsBlurEffect

    def create_effect(self):
        return QGraphicsBlurEffect(blurHints=QGraphicsBlurEffect.BlurHint.AnimationHint)

    def get_end_value(self) -> float:
        return 0

    def get_start_value(self) -> float:
        return 100

    def on_progress(self, progress: float, raw_value: float):
        self.image_container.setOpacity(raw_value)
        effect = self.get_effect()
        effect.setBlurRadius(progress)
