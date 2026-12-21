from slida.v2.qt.transitions.base import BaseTransition


class FadeTransition(BaseTransition):
    def on_progress(self, progress: float, raw_value: float):
        self.image_container.setOpacity(progress)
