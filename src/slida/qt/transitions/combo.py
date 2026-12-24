from typing import ClassVar

from slida.qt.transitions.base import BaseTransition


class BaseComboTransition(BaseTransition):
    child_classes: ClassVar[list[type[BaseTransition]]]
    child_transitions: list[BaseTransition]

    def __str__(self) -> str:
        rows = [f"{self.__class__.__name__}(child_transitions=["]
        for child in self.child_transitions:
            child_str = "\n".join([f"    {row}" for row in str(child).split("\n")])
            rows.append(f"  {child_str},")
        rows.append("])")
        return "\n".join(rows)

    def deleteLater(self):
        super().deleteLater()
        for child in self.child_transitions:
            child.deleteLater()

    def on_start(self):
        super().on_start()
        for child in self.child_transitions:
            child.start()

    def set_user_settings(self, value: dict):
        super().set_user_settings(value)
        for child in self.child_transitions:
            child.set_user_settings(value)

    def setup(self):
        self.child_transitions = [
            cls(
                image_container=self.image_container,
                duration=self.duration(),
                role=self.role,
                backwards=self.backwards,
                user_settings_keys=self.user_settings_keys,
            )
            for cls in self.child_classes
        ]
