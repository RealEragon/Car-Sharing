"""Unit tests for the Rent & Booking Service.

Tests cover state transitions, business rule validation, and error handling.
Run with: python -m pytest test_rent_service.py -v
"""

import unittest
from uuid import uuid4

from models import Car, CarStatus, User, UserStatus
from services import RentAndBookingService, RentalOperationError
from states import InvalidStateTransitionError


class TestRentalSessionStateTransitions(unittest.TestCase):
    """Test cases for rental session state machine."""

    def setUp(self) -> None:
        """Initialize service and test data before each test."""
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

    def test_complete_successful_rental_flow(self) -> None:
        """Test the full rental lifecycle from creation to completion."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)

        self.assertEqual(self.service.get_session_status(session.session_id), "Created")
        self.assertEqual(self.car.status, CarStatus.LOCKED)

        self.service.start_inspection(session.session_id)
        self.assertEqual(self.service.get_session_status(session.session_id), "Inspection")

        self.service.unlock_car(session.session_id)
        self.assertEqual(self.car.status, CarStatus.UNLOCKED)
        self.assertTrue(session.inspection_completed)

        self.service.start_ride(session.session_id)
        self.assertEqual(self.service.get_session_status(session.session_id), "Driving")

        total_cost = self.service.complete_rental(session.session_id)
        self.assertEqual(session.current_stage, "Completed")
        self.assertEqual(self.car.status, CarStatus.AVAILABLE)
        self.assertGreater(total_cost, 0)

    def test_cannot_unlock_in_created_state(self) -> None:
        """Test that unlocking is not allowed in Created state."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)

        with self.assertRaises(RentalOperationError) as context:
            self.service.unlock_car(session.session_id)

        self.assertIn("Невозможно разблокировать", str(context.exception))

    def test_cannot_start_ride_without_inspection(self) -> None:
        """Test that ride cannot start without completing inspection."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)
        self.service.start_inspection(session.session_id)

        with self.assertRaises(RentalOperationError) as context:
            self.service.start_ride(session.session_id)

        self.assertIn("без завершения осмотра", str(context.exception))

    def test_cannot_operate_on_completed_session(self) -> None:
        """Test that operations fail on completed sessions."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)
        self.service.start_inspection(session.session_id)
        self.service.unlock_car(session.session_id)
        self.service.start_ride(session.session_id)
        self.service.complete_rental(session.session_id)

        with self.assertRaises(RentalOperationError):
            self.service.unlock_car(session.session_id)

    def test_inactive_user_cannot_rent(self) -> None:
        """Test that suspended users cannot create rental sessions."""
        self.user.status = UserStatus.SUSPENDED

        with self.assertRaises(RentalOperationError) as context:
            self.service.create_rental_session(self.user.user_id, self.car.car_id)

        self.assertIn("неактивен", str(context.exception))

    def test_unavailable_car_cannot_be_rented(self) -> None:
        """Test that cars in maintenance cannot be rented."""
        self.car.status = CarStatus.MAINTENANCE

        with self.assertRaises(RentalOperationError) as context:
            self.service.create_rental_session(self.user.user_id, self.car.car_id)

        self.assertIn("недоступен", str(context.exception))

    def test_low_fuel_car_cannot_be_rented(self) -> None:
        """Test that cars with low fuel cannot be rented."""
        self.car.fuel_level = 5.0

        with self.assertRaises(RentalOperationError):
            self.service.create_rental_session(self.user.user_id, self.car.car_id)

    def test_session_cost_calculation(self) -> None:
        """Test that rental cost is calculated correctly."""
        session = self.service.create_rental_session(self.user.user_id, self.car.car_id)
        self.service.start_inspection(session.session_id)
        self.service.unlock_car(session.session_id)
        self.service.start_ride(session.session_id)

        total_cost = self.service.complete_rental(session.session_id)

        self.assertIsNotNone(session.end_time)
        self.assertEqual(total_cost, session.total_cost)
        self.assertGreater(total_cost, 0)


class TestCarModel(unittest.TestCase):
    """Test cases for Car model business logic."""

    def test_car_availability_check(self) -> None:
        """Test car availability validation logic."""
        car = Car(
            car_id=uuid4(),
            plate_number="T123ES777",
            model="Tesla Model S",
            status=CarStatus.AVAILABLE,
            fuel_level=50.0,
        )

        self.assertTrue(car.is_available())

        car.fuel_level = 5.0
        self.assertFalse(car.is_available())

        car.fuel_level = 50.0
        car.status = CarStatus.MAINTENANCE
        self.assertFalse(car.is_available())


if __name__ == "__main__":
    unittest.main()
