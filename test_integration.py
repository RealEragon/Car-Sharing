"""Интеграционные тесты для проверки взаимодействия компонентов системы.

Эти тесты проверяют полные сценарии использования с взаимодействием
нескольких компонентов: сервисов, моделей и состояний.
"""

import unittest
from datetime import datetime, timedelta
from uuid import uuid4

from models import Car, CarStatus, TelematicsData, User, UserStatus
from services import RentAndBookingService, RentalOperationError


class TestFullRentalFlow(unittest.TestCase):
    """Интеграционные тесты полного процесса аренды."""

    def setUp(self) -> None:
        """Настройка тестового окружения."""
        self.service = RentAndBookingService()
        self.user = User(
            user_id=uuid4(), phone_number="+79991234567", status=UserStatus.ACTIVE
        )
        self.car = Car(
            car_id=uuid4(),
            plate_number="A123BC777",
            model="Tesla Model 3",
            status=CarStatus.AVAILABLE,
            fuel_level=85.0,
        )
        self.service.register_user(self.user)
        self.service.register_car(self.car)

    def test_complete_rental_workflow_integration(self) -> None:
        """Интеграционный тест: полный процесс аренды от начала до конца."""
        # Шаг 1: Создание сессии
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)
        self.assertIsNotNone(session.session_id)
        self.assertEqual(session.user_id, self.user.user_id)
        self.assertEqual(session.car_id, self.car.car_id)
        self.assertEqual(self.car.status, CarStatus.LOCKED)

        # Шаг 2: Начало осмотра
        self.service.start_inspection(session.session_id)
        self.assertEqual(self.service.get_session_status(session.session_id), "Inspection")
        self.assertEqual(self.car.status, CarStatus.IN_USE)

        # Шаг 3: Разблокировка автомобиля
        self.service.unlock_car(session.session_id)
        self.assertEqual(self.car.status, CarStatus.UNLOCKED)
        self.assertTrue(session.inspection_completed)

        # Шаг 4: Начало поездки
        self.service.start_ride(session.session_id)
        self.assertEqual(self.service.get_session_status(session.session_id), "Driving")

        # Шаг 5: Завершение аренды
        total_cost = self.service.complete_rental(session.session_id)
        self.assertEqual(session.current_stage, "Completed")
        self.assertEqual(self.car.status, CarStatus.AVAILABLE)
        self.assertGreater(total_cost, 0)
        self.assertIsNotNone(session.end_time)

    def test_multiple_sequential_rentals(self) -> None:
        """Тест последовательных аренд одного автомобиля разными пользователями."""
        # Первая аренда
        user1 = self.user
        session1 = self.service.create_rental_session(user1.user_id, self.car.car_id)
        self.service.start_inspection(session1.session_id)
        self.service.unlock_car(session1.session_id)
        self.service.start_ride(session1.session_id)
        self.service.complete_rental(session1.session_id)

        # Проверяем что автомобиль доступен
        self.assertEqual(self.car.status, CarStatus.AVAILABLE)

        # Вторая аренда другим пользователем
        user2 = User(
            user_id=uuid4(), phone_number="+79997654321", status=UserStatus.ACTIVE
        )
        self.service.register_user(user2)

        session2 = self.service.create_rental_session(user2.user_id, self.car.car_id)
        self.assertIsNotNone(session2)
        self.assertNotEqual(session1.session_id, session2.session_id)
        self.assertEqual(session2.user_id, user2.user_id)

    def test_car_telemetrics_integration(self) -> None:
        """Тест интеграции с телематическими данными автомобиля."""
        # Создаем телематические данные
        telematics = TelematicsData(
            latitude=55.7558,
            longitude=37.6173,
            current_fuel=75.0,
            timestamp=datetime.now(),
        )

        # Обновляем данные автомобиля
        self.car.update_telematics(telematics)

        # Проверяем что данные обновились
        self.assertEqual(self.car.fuel_level, 75.0)
        self.assertEqual(self.car.telematics_data.latitude, 55.7558)
        self.assertEqual(self.car.telematics_data.longitude, 37.6173)

        # Проверяем что автомобиль все еще доступен
        self.assertTrue(self.car.is_available())

    def test_rental_with_low_fuel_prevention(self) -> None:
        """Тест предотвращения аренды автомобиля с низким уровнем топлива."""
        # Создаем автомобиль с низким уровнем топлива
        low_fuel_car = Car(
            car_id=uuid4(),
            plate_number="B999XY777",
            model="BMW X5",
            status=CarStatus.AVAILABLE,
            fuel_level=5.0,
        )
        self.service.register_car(low_fuel_car)

        # Пытаемся создать сессию
        with self.assertRaises(RentalOperationError) as context:
            self.service.create_rental_session(self.user.user_id, low_fuel_car.car_id)

        self.assertIn("недоступен", str(context.exception))

    def test_concurrent_rental_attempts_prevention(self) -> None:
        """Тест предотвращения одновременной аренды одного автомобиля."""
        # Первый пользователь начинает аренду
        session1 = self.service.create_rental_session(self.user.user_id, self.car.car_id)
        self.service.start_inspection(session1.session_id)

        # Второй пользователь пытается арендовать тот же автомобиль
        user2 = User(
            user_id=uuid4(), phone_number="+79995551234", status=UserStatus.ACTIVE
        )
        self.service.register_user(user2)

        # Должна возникнуть ошибка
        with self.assertRaises(RentalOperationError) as context:
            self.service.create_rental_session(user2.user_id, self.car.car_id)

        self.assertIn("недоступен", str(context.exception))

    def test_rental_cost_calculation_accuracy(self) -> None:
        """Тест точности расчета стоимости аренды."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)
        self.service.start_inspection(session.session_id)
        self.service.unlock_car(session.session_id)
        self.service.start_ride(session.session_id)

        # Имитируем задержку
        import time
        time.sleep(0.1)

        total_cost = self.service.complete_rental(session.session_id)

        # Проверяем что стоимость рассчитана
        self.assertGreater(total_cost, 0)
        self.assertEqual(total_cost, session.total_cost)

        # Проверяем минимальную стоимость (1 минута * 0.5 = 0.5)
        self.assertGreaterEqual(total_cost, 0.5)

    def test_user_status_validation_integration(self) -> None:
        """Тест валидации статуса пользователя при создании сессии."""
        # Блокируем пользователя
        self.user.status = UserStatus.BLOCKED

        # Пытаемся создать сессию
        with self.assertRaises(RentalOperationError) as context:
            self.service.create_rental_session(self.user.user_id, self.car.car_id)

        self.assertIn("неактивен", str(context.exception))

        # Восстанавливаем пользователя
        self.user.status = UserStatus.ACTIVE
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)
        self.assertIsNotNone(session)


class TestStateTransitionsIntegration(unittest.TestCase):
    """Интеграционные тесты переходов между состояниями."""

    def setUp(self) -> None:
        """Настройка тестового окружения."""
        self.service = RentAndBookingService()
        self.user = User(
            user_id=uuid4(), phone_number="+79991111111", status=UserStatus.ACTIVE
        )
        self.car = Car(
            car_id=uuid4(),
            plate_number="C777KK199",
            model="Mercedes-Benz",
            status=CarStatus.AVAILABLE,
            fuel_level=90.0,
        )
        self.service.register_user(self.user)
        self.service.register_car(self.car)

    def test_state_transitions_with_car_status_sync(self) -> None:
        """Тест синхронизации статусов автомобиля и состояний сессии."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)

        # Created → автомобиль заблокирован
        self.assertEqual(self.car.status, CarStatus.LOCKED)

        # Inspection → автомобиль в использовании
        self.service.start_inspection(session.session_id)
        self.assertEqual(self.car.status, CarStatus.IN_USE)

        # Unlock → автомобиль разблокирован
        self.service.unlock_car(session.session_id)
        self.assertEqual(self.car.status, CarStatus.UNLOCKED)

        # Driving → автомобиль в использовании
        self.service.start_ride(session.session_id)
        self.assertEqual(self.car.status, CarStatus.IN_USE)

        # Completed → автомобиль доступен
        self.service.complete_rental(session.session_id)
        self.assertEqual(self.car.status, CarStatus.AVAILABLE)

    def test_invalid_state_transitions_prevented(self) -> None:
        """Тест предотвращения недопустимых переходов состояний."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)

        # Попытка начать поездку без осмотра
        with self.assertRaises(RentalOperationError):
            self.service.start_ride(session.session_id)

        # Попытка разблокировать без начала осмотра
        with self.assertRaises(RentalOperationError):
            self.service.unlock_car(session.session_id)


if __name__ == "__main__":
    unittest.main()
