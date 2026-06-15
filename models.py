"""Доменные модели для сервиса аренды и бронирования автомобилей.

Данный модуль определяет основные структуры данных, представляющие бизнес-домен.
Все модели используют аннотации типов и следуют принципам неизменяемости где это уместно.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4


class UserStatus(Enum):
    """Статус учетной записи пользователя."""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    BLOCKED = "blocked"


class CarStatus(Enum):
    """Текущий статус доступности автомобиля."""
    AVAILABLE = "available"
    IN_USE = "in_use"
    MAINTENANCE = "maintenance"
    LOCKED = "locked"
    UNLOCKED = "unlocked"


@dataclass
class User:
    """Представляет зарегистрированного пользователя в системе каршеринга."""
    user_id: UUID
    phone_number: str
    status: UserStatus = UserStatus.ACTIVE

    def is_active(self) -> bool:
        """Проверяет, может ли пользователь выполнять операции аренды."""
        return self.status == UserStatus.ACTIVE


@dataclass
class TelematicsData:
    """Данные в реальном времени от телематической системы автомобиля."""
    latitude: float
    longitude: float
    current_fuel: float
    timestamp: datetime = field(default_factory=datetime.now)

    def validate(self) -> bool:
        """Валидирует диапазоны телематических данных."""
        return (
            -90 <= self.latitude <= 90
            and -180 <= self.longitude <= 180
            and 0 <= self.current_fuel <= 100
        )


@dataclass
class Car:
    """Представляет физический автомобиль в парке каршеринга."""
    car_id: UUID
    plate_number: str
    model: str
    status: CarStatus = CarStatus.AVAILABLE
    fuel_level: float = 100.0
    telematics_data: Optional[TelematicsData] = None

    def update_telematics(self, data: TelematicsData) -> None:
        """Обновляет текущую телематическую информацию автомобиля."""
        if not data.validate():
            raise ValueError("Некорректные телематические данные")
        self.telematics_data = data
        self.fuel_level = data.current_fuel

    def is_available(self) -> bool:
        """Проверяет, может ли автомобиль быть арендован."""
        return self.status == CarStatus.AVAILABLE and self.fuel_level > 10.0


@dataclass
class RentalSession:
    """Представляет активную или завершенную сессию аренды автомобиля.

    Жизненный цикл сессии управляется через паттерн State.
    Переходы между состояниями обеспечиваются через связанный объект состояния.
    """
    session_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    car_id: UUID = field(default_factory=uuid4)
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    current_stage: str = "Created"
    total_cost: float = 0.0
    inspection_completed: bool = False

    def calculate_cost(self, rate_per_minute: float = 0.5) -> float:
        """Рассчитывает стоимость аренды на основе длительности.

        Минимальная стоимость - за 1 минуту для обеспечения ненулевой стоимости.
        """
        if self.end_time:
            duration_minutes = (self.end_time - self.start_time).total_seconds() / 60
            duration_minutes = max(duration_minutes, 1.0)
            self.total_cost = duration_minutes * rate_per_minute
        return self.total_cost
