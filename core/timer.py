import time


class Timer:
    """Timer para medição de elapsed time com precisão em milissegundos."""

    __slots__ = ("_start",)

    def __init__(self) -> None:
        self._start = time.perf_counter()

    def elapsed_ms(self) -> float:
        """Retorna tempo decorrido em milissegundos (2 casas decimais)."""
        return round((time.perf_counter() - self._start) * 1000, 2)
