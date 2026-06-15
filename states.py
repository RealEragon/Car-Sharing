"""Реализация паттерна State для управления жизненным циклом RentalSession.

Данный модуль реализует паттерн проектирования State для чистого управления переходами
между различными стадиями сессии аренды. Каждое состояние определяет, какие действия
разрешены, и обеспечивает соблюдение бизнес-правил.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models import RentalSession, Car


class RentalSessionState(ABC):
    """Абстрактный базовый класс для состояний сессии аренды.

    Каждое конкретное состояние должно реализовать методы для переходов между состояниями
    и определить, какие операции разрешены в данном состоянии.
    """

    @abstractmethod
    def start_inspection(self, session: "RentalSession", car: "Car") -> None:
        """Переход в состояние осмотра."""
        pass

    @abstractmethod
    def start_ride(self, session: "RentalSession", car: "Car") -> None:
        """Переход в состояние поездки."""
        pass

    @abstractmethod
    def complete_rental(self, session: "RentalSession", car: "Car") -> None:
        """Переход в состояние завершения."""
        pass

    @abstractmethod
    def can_unlock(self) -> bool:
        """Проверяет, разрешена ли разблокировка автомобиля в этом состоянии."""
        pass

    @abstractmethod
    def get_state_name(self) -> str:
        """Возвращает человекочитаемое имя этого состояния."""
        pass


class CreatedState(RentalSessionState):
    """Начальное состояние при создании новой сессии аренды."""

    def start_inspection(self, session: "RentalSession", car: "Car") -> None:
        from models import CarStatus

        session.current_stage = "Inspection"
        session._state = InspectionState()
        car.status = CarStatus.IN_USE

    def start_ride(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError(
            "Невозможно начать поездку без предварительного осмотра"
        )

    def complete_rental(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError(
            "Невозможно завершить аренду из состояния Created"
        )

    def can_unlock(self) -> bool:
        return False

    def get_state_name(self) -> str:
        return "Created"


class InspectionState(RentalSessionState):
    """Состояние, когда пользователь осматривает автомобиль перед поездкой."""

    def start_inspection(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError("Уже в состоянии осмотра")

    def start_ride(self, session: "RentalSession", car: "Car") -> None:
        from models import CarStatus

        if not session.inspection_completed:
            raise InvalidStateTransitionError(
                "Невозможно начать поездку без завершения осмотра"
            )

        session.current_stage = "Driving"
        session._state = DrivingState()
        car.status = CarStatus.IN_USE

    def complete_rental(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError(
            "Невозможно завершить аренду из состояния осмотра без поездки"
        )

    def can_unlock(self) -> bool:
        return True

    def get_state_name(self) -> str:
        return "Inspection"


class DrivingState(RentalSessionState):
    """Состояние, когда автомобиль активно используется в поездке."""

    def start_inspection(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError("Невозможно начать осмотр во время поездки")

    def start_ride(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError("Уже в состоянии поездки")

    def complete_rental(self, session: "RentalSession", car: "Car") -> None:
        from models import CarStatus

        session.current_stage = "Completed"
        session.end_time = datetime.now()
        session._state = CompletedState()
        car.status = CarStatus.LOCKED
        session.calculate_cost()

    def can_unlock(self) -> bool:
        return True

    def get_state_name(self) -> str:
        return "Driving"


class CompletedState(RentalSessionState):
    """Терминальное состояние после завершения сессии аренды."""

    def start_inspection(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError("Сессия аренды завершена")

    def start_ride(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError("Сессия аренды завершена")

    def complete_rental(self, session: "RentalSession", car: "Car") -> None:
        raise InvalidStateTransitionError("Сессия аренды уже завершена")

    def can_unlock(self) -> bool:
        return False

    def get_state_name(self) -> str:
        return "Completed"


class InvalidStateTransitionError(Exception):
    """Исключение при попытке недопустимого перехода между состояниями."""
    pass
