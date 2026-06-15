"""Основная бизнес-логика для сервиса аренды и бронирования.

Данный модуль реализует сервисный слой, который оркеструет операции аренды,
управляет переходами состояний и координирует работу с симулированными внешними сервисами.
"""

from typing import Dict, Optional
from uuid import UUID

from models import Car, CarStatus, RentalSession, User
from states import CreatedState, InvalidStateTransitionError


class RentAndBookingService:
    """Сервис управления сессиями аренды и удаленного управления автомобилем.

    Этот сервис выступает в роли фасада для операций аренды, координируя
    взаимодействие пользователей, автомобилей и сессий аренды с соблюдением бизнес-правил.
    """

    def __init__(self) -> None:
        self._active_sessions: Dict[UUID, RentalSession] = {}
        self._cars: Dict[UUID, Car] = {}
        self._users: Dict[UUID, User] = {}

    def register_user(self, user: User) -> None:
        """Регистрирует пользователя в системе."""
        self._users[user.user_id] = user

    def register_car(self, car: Car) -> None:
        """Регистрирует автомобиль в парке."""
        self._cars[car.car_id] = car

    def create_rental_session(self, user_id: UUID, car_id: UUID) -> RentalSession:
        """Создает новую сессию аренды для пользователя и автомобиля.

        Проверяет статус пользователя и доступность автомобиля перед созданием сессии.
        """
        user = self._get_user(user_id)
        car = self._get_car(car_id)

        if not user.is_active():
            raise RentalOperationError(f"Пользователь {user_id} неактивен")

        if not car.is_available():
            raise RentalOperationError(f"Автомобиль {car_id} недоступен")

        session = RentalSession(user_id=user_id, car_id=car_id)
        session._state = CreatedState()

        self._active_sessions[session.session_id] = session
        car.status = CarStatus.LOCKED

        return session

    def start_inspection(self, session_id: UUID) -> None:
        """Начинает фазу предполетного осмотра."""
        session = self._get_active_session(session_id)
        car = self._get_car(session.car_id)

        try:
            session._state.start_inspection(session, car)
        except InvalidStateTransitionError as e:
            raise RentalOperationError(str(e))

    def unlock_car(self, session_id: UUID) -> None:
        """Отправляет команду разблокировки автомобиля через телематику.

        Симулирует взаимодействие с телематическим сервисом
        и аппаратным обеспечением автомобиля для удаленной разблокировки.
        """
        session = self._get_active_session(session_id)
        car = self._get_car(session.car_id)

        if not session._state.can_unlock():
            raise RentalOperationError(
                f"Невозможно разблокировать автомобиль в состоянии {session._state.get_state_name()}"
            )

        self._send_unlock_command(car)
        session.inspection_completed = True

    def start_ride(self, session_id: UUID) -> None:
        """Начинает активную фазу поездки."""
        session = self._get_active_session(session_id)
        car = self._get_car(session.car_id)

        try:
            session._state.start_ride(session, car)
        except InvalidStateTransitionError as e:
            raise RentalOperationError(str(e))

    def complete_rental(self, session_id: UUID) -> float:
        """Завершает сессию аренды и рассчитывает итоговую стоимость.

        Возвращает общую стоимость аренды.
        """
        session = self._get_active_session(session_id)
        car = self._get_car(session.car_id)

        try:
            session._state.complete_rental(session, car)
        except InvalidStateTransitionError as e:
            raise RentalOperationError(str(e))

        car.status = CarStatus.AVAILABLE
        del self._active_sessions[session_id]

        return session.total_cost

    def get_session_status(self, session_id: UUID) -> str:
        """Получает текущее состояние сессии аренды."""
        session = self._get_active_session(session_id)
        return session._state.get_state_name()

    def _send_unlock_command(self, car: Car) -> None:
        """Симулирует отправку команды разблокировки телематическому сервису."""
        car.status = CarStatus.UNLOCKED

    def _get_user(self, user_id: UUID) -> User:
        """Получает пользователя или выбрасывает ошибку, если не найден."""
        user = self._users.get(user_id)
        if not user:
            raise RentalOperationError(f"Пользователь {user_id} не найден")
        return user

    def _get_car(self, car_id: UUID) -> Car:
        """Получает автомобиль или выбрасывает ошибку, если не найден."""
        car = self._cars.get(car_id)
        if not car:
            raise RentalOperationError(f"Автомобиль {car_id} не найден")
        return car

    def _get_active_session(self, session_id: UUID) -> RentalSession:
        """Получает активную сессию или выбрасывает ошибку, если не найдена."""
        session = self._active_sessions.get(session_id)
        if not session:
            raise RentalOperationError(f"Нет активной сессии {session_id}")
        return session


class RentalOperationError(Exception):
    """Исключение при сбое операции аренды из-за нарушения бизнес-правил."""
    pass
