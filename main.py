"""Демонстрационный скрипт для сервиса аренды и бронирования автомобилей.

Этот скрипт демонстрирует как успешные, так и ошибочные сценарии процесса аренды,
показывая применение паттерна State и корректную обработку ошибок.
"""

from uuid import uuid4

from models import Car, CarStatus, User, UserStatus
from services import RentAndBookingService, RentalOperationError


def print_section(title: str) -> None:
    """Выводит отформатированный заголовок раздела."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


def successful_rental_scenario() -> None:
    """Демонстрирует полный успешный сценарий аренды."""
    print_section("УСПЕШНЫЙ СЦЕНАРИЙ АРЕНДЫ")

    service = RentAndBookingService()

    user = User(user_id=uuid4(), phone_number="+79991234567", status=UserStatus.ACTIVE)
    car = Car(
        car_id=uuid4(),
        plate_number="A123BC777",
        model="Tesla Model 3",
        status=CarStatus.AVAILABLE,
        fuel_level=85.0,
    )

    service.register_user(user)
    service.register_car(car)

    print(f"[OK] Пользователь зарегистрирован: {user.phone_number}")
    print(f"[OK] Автомобиль зарегистрирован: {car.plate_number} ({car.model})")

    session = service.create_rental_session(user.user_id, car.car_id)
    print(f"\n[OK] Создана сессия аренды: {session.session_id}")
    print(f"  Текущая стадия: {service.get_session_status(session.session_id)}")
    print(f"  Статус автомобиля: {car.status.value}")

    service.start_inspection(session.session_id)
    print(f"\n[OK] Начата фаза осмотра")
    print(f"  Текущая стадия: {service.get_session_status(session.session_id)}")

    service.unlock_car(session.session_id)
    print(f"\n[OK] Автомобиль успешно разблокирован")
    print(f"  Статус автомобиля: {car.status.value}")
    print(f"  Осмотр завершен: {session.inspection_completed}")

    service.start_ride(session.session_id)
    print(f"\n[OK] Поездка началась")
    print(f"  Текущая стадия: {service.get_session_status(session.session_id)}")
    print(f"  Статус автомобиля: {car.status.value}")

    total_cost = service.complete_rental(session.session_id)
    print(f"\n[OK] Аренда завершена")
    print(f"  Текущая стадия: {session.current_stage}")
    print(f"  Статус автомобиля: {car.status.value}")
    print(f"  Общая стоимость: ${total_cost:.2f}")


def error_scenario_unlock_completed_session() -> None:
    """Демонстрирует обработку ошибки при попытке разблокировки завершенной сессии."""
    print_section("СЦЕНАРИЙ ОШИБКИ: Разблокировка завершенной сессии")

    service = RentAndBookingService()

    user = User(user_id=uuid4(), phone_number="+79997654321", status=UserStatus.ACTIVE)
    car = Car(
        car_id=uuid4(),
        plate_number="X999YZ777",
        model="BMW 3 Series",
        status=CarStatus.AVAILABLE,
        fuel_level=95.0,
    )

    service.register_user(user)
    service.register_car(car)

    session = service.create_rental_session(user.user_id, car.car_id)
    service.start_inspection(session.session_id)
    service.unlock_car(session.session_id)
    service.start_ride(session.session_id)
    service.complete_rental(session.session_id)

    print(f"[OK] Сессия аренды {session.session_id} завершена нормально")
    print(f"  Финальная стадия: {session.current_stage}")

    print(f"\n[ПОПЫТКА] Попытка разблокировать автомобиль после завершения сессии...")

    try:
        service.unlock_car(session.session_id)
        print("  [ОШИБКА] Операция должна была провалиться!")
    except RentalOperationError as e:
        print(f"  [OK] Корректно отклонено: {e}")


def error_scenario_start_ride_without_inspection() -> None:
    """Демонстрирует обработку ошибки при попытке пропустить осмотр."""
    print_section("СЦЕНАРИЙ ОШИБКИ: Начало поездки без осмотра")

    service = RentAndBookingService()

    user = User(user_id=uuid4(), phone_number="+79995551234", status=UserStatus.ACTIVE)
    car = Car(
        car_id=uuid4(),
        plate_number="K777LM199",
        model="Hyundai Sonata",
        status=CarStatus.AVAILABLE,
        fuel_level=70.0,
    )

    service.register_user(user)
    service.register_car(car)

    session = service.create_rental_session(user.user_id, car.car_id)
    service.start_inspection(session.session_id)

    print(f"[OK] Создана сессия и начат осмотр")
    print(f"\n[ПОПЫТКА] Попытка начать поездку без разблокировки автомобиля...")

    try:
        service.start_ride(session.session_id)
        print("  [ОШИБКА] Операция должна была провалиться!")
    except RentalOperationError as e:
        print(f"  [OK] Корректно отклонено: {e}")


def main() -> None:
    """Запускает все демонстрационные сценарии."""
    print("\n" + "=" * 60)
    print("  СЕРВИС АРЕНДЫ И БРОНИРОВАНИЯ АВТОМОБИЛЕЙ")
    print("  Демонстрация реализации паттерна State")
    print("=" * 60)

    successful_rental_scenario()
    error_scenario_unlock_completed_session()
    error_scenario_start_ride_without_inspection()

    print("\n" + "=" * 60)
    print("  Все сценарии выполнены")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
