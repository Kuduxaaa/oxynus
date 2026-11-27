"""
Engine registry.

Engines register themselves with `@engine_registry.register`. The registry
resolves the engine names in a scan config into a pipeline and rejects
unknown names, so third-party engines (plugins) only need to register to
become available to the API and the UI.
"""

from typing import Dict, List, Type

from app.core.exceptions import PhantomError
from app.engines.base import Engine


class UnknownEngineError(PhantomError):
    """
    Raised when a scan config references an engine that is not registered.
    """

    code = 'unknown_engine'


class EngineRegistry:
    """
    Name to engine class mapping.
    """

    def __init__(self) -> None:
        self._engines: Dict[str, Type[Engine]] = {}

    def register(self, engine_cls: Type[Engine]) -> Type[Engine]:
        """
        Register an engine class; usable as a decorator.

        Args:
            engine_cls: Engine subclass with a unique `name`.

        Returns:
            The same class.

        Raises:
            ValueError: If the name is already taken.
        """

        if engine_cls.name in self._engines:
            raise ValueError(f'Engine "{engine_cls.name}" is already registered')

        self._engines[engine_cls.name] = engine_cls

        return engine_cls

    def available(self) -> List[Type[Engine]]:
        """
        List registered engine classes.

        Returns:
            Engine classes in registration order.
        """

        return list(self._engines.values())

    def validate(self, names: List[str]) -> None:
        """
        Ensure every name refers to a registered engine.

        Args:
            names: Engine names from a scan config.

        Raises:
            UnknownEngineError: If any name is unknown.
        """

        unknown = [name for name in names if name not in self._engines]

        if unknown:
            raise UnknownEngineError(f'Unknown engine(s): {", ".join(unknown)}')

    def pipeline(self, names: List[str]) -> List[Engine]:
        """
        Instantiate the engines for a pipeline in the given order.

        Args:
            names: Engine names from a scan config.

        Returns:
            Engine instances.
        """

        self.validate(names)

        return [self._engines[name]() for name in names]


engine_registry = EngineRegistry()
