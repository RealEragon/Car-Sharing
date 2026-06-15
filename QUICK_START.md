# Руководство по быстрому старту

## Запуск проекта

### 1. Запуск демонстрации
```bash
python main.py
```

**Ожидаемый вывод:**
- ✓ Успешный процесс аренды (Created → Inspection → Driving → Completed)
- ✓ Сценарии ошибок с корректной обработкой исключений
- ✓ Расчет стоимости: $0.50 минимальная плата

### 2. Запуск тестов
```bash
python -m unittest test_rent_service.py -v
```

**Ожидаемый результат:** Все 9 тестов проходят

### 3. Тестирование отдельных сценариев

```python
from uuid import uuid4
from models import User, Car, UserStatus, CarStatus
from services import RentAndBookingService

# Инициализация
service = RentAndBookingService()
user = User(uuid4(), "+79991234567", UserStatus.ACTIVE)
car = Car(uuid4(), "A123BC777", "Tesla Model 3", CarStatus.AVAILABLE, 85.0)

service.register_user(user)
service.register_car(car)

# Полный процесс
session = service.create_rental_session(user.user_id, car.car_id)
service.start_inspection(session.session_id)
service.unlock_car(session.session_id)
service.start_ride(session.session_id)
cost = service.complete_rental(session.session_id)
```

## Переходы состояний

```
┌─────────┐  start_inspection()  ┌────────────┐
│ Created ├────────────────────>│ Inspection │
└─────────┘                      └──────┬─────┘
                                        │
                                unlock_car()
                                        │
                                        v
                                ┌───────────┐
                     ┌──────────┤  Driving  │
                     │          └───────────┘
              start_ride()             │
                                complete_rental()
                                       │
                                       v
                                ┌───────────┐
                                │ Completed │
                                └───────────┘
```

## Ключевые классы

| Класс | Назначение | Ключевые методы |
|-------|-----------|----------------|
| `RentAndBookingService` | Главный оркестратор сервиса | `create_rental_session()`, `unlock_car()`, `complete_rental()` |
| `RentalSession` | Основная доменная сущность | `calculate_cost()` |
| `CreatedState` | Начальное состояние | `start_inspection()` |
| `InspectionState` | Предполетный осмотр | `unlock_car()`, `start_ride()` |
| `DrivingState` | Активная аренда | `complete_rental()` |
| `CompletedState` | Терминальное состояние | (все операции заблокированы) |

## Распространенные ошибки

### InvalidStateTransitionError
**Причина:** Попытка недопустимого перехода состояния  
**Пример:** Попытка начать поездку без осмотра  
**Решение:** Следуйте правильному потоку состояний

### RentalOperationError
**Причина:** Нарушение бизнес-правила  
**Пример:** Неактивный пользователь или недоступный автомобиль  
**Решение:** Проверьте статус пользователя/автомобиля перед операциями

## Структура проекта
```
лр3/
├── models.py              # Доменные сущности
├── states.py              # Паттерн State (4 состояния)
├── services.py            # Бизнес-логика
├── main.py                # Демонстрационный скрипт
├── test_rent_service.py   # Юнит-тесты (9 тестов)
├── README.md              # Полная документация
└── QUICK_START.md         # Этот файл
```

## Для сдачи университетской работы

**Включите эти файлы:**
1. Все `.py` файлы (models, states, services, main, test)
2. README.md
3. QUICK_START.md (этот файл)

**Продемонстрируйте:**
- Запустите `python main.py` чтобы показать рабочую реализацию
- Запустите тесты чтобы доказать 100% успешное прохождение
- Объясните паттерн State в `states.py`

## Объяснение паттерна

**Почему паттерн State?**
- Устраняет сложные цепочки if/else
- Каждое состояние владеет своим поведением
- Легко добавлять новые состояния
- Автоматически обеспечивает соблюдение бизнес-правил

**Альтернативные подходы (хуже):**
```python
# ПЛОХО: Без паттерна State
def unlock_car(session):
    if session.stage == "created":
        raise Error("Невозможно разблокировать")
    elif session.stage == "inspection":
        # логика разблокировки
    elif session.stage == "driving":
        # логика разблокировки
    elif session.stage == "completed":
        raise Error("Невозможно разблокировать")
```

**Наш подход (лучше):**
```python
# ХОРОШО: С паттерном State
def unlock_car(session):
    if not session._state.can_unlock():
        raise Error("Невозможно разблокировать")
    self._send_unlock_command(car)
```

---

**Вопросы?** Обратитесь к README.md для детального объяснения.
