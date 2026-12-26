"""
GenerativeGaming — USB/Bluetooth Gamepad & Keyboard Input Poller
Supports physical controllers via pygame/SDL2 when installed, with clean keyboard fallback.
"""

from typing import Optional

SDL_BUTTON_MAP = {
    0: "A",  # Xbox A / PlayStation Cross
    1: "B",  # Xbox B / PlayStation Circle
    2: "X",  # Xbox X / PlayStation Square
    3: "Y",  # Xbox Y / PlayStation Triangle
}


class UniversalControllerPoller:
    def __init__(self) -> None:
        self._pygame = None
        self._joystick = None
        try:
            import pygame  # type: ignore
            pygame.init()
            pygame.joystick.init()
            if pygame.joystick.get_count() > 0:
                js = pygame.joystick.Joystick(0)
                js.init()
                self._pygame = pygame
                self._joystick = js
        except Exception:
            self._pygame = None
            self._joystick = None

    @property
    def has_hardware_gamepad(self) -> bool:
        return self._joystick is not None

    @property
    def device_name(self) -> str:
        if self._joystick is not None:
            return str(self._joystick.get_name())
        return "Keyboard Fallback (A/B/X/Y)"

    @staticmethod
    def normalize_button_code(raw_code: int) -> Optional[str]:
        return SDL_BUTTON_MAP.get(raw_code)

    def poll_next_action(self) -> Optional[str]:
        if self._pygame is not None and self._joystick is not None:
            for event in self._pygame.event.get():
                if event.type == self._pygame.JOYBUTTONDOWN:
                    mapped = self.normalize_button_code(int(event.button))
                    if mapped:
                        return mapped
            return None

        raw = input("Press [A/B/X/Y] (or Q to quit): ").strip().upper()
        if raw == "Q":
            return "QUIT"
        return raw if raw in ("A", "B", "X", "Y") else None
