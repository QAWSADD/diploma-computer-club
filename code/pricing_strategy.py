"""Strategy: change pricing rules without changing BookingService. Python 3.10+."""
from dataclasses import dataclass
from typing import Protocol

def validate(rate: int, minutes: int) -> None:
    if type(rate) is not int or rate <= 0:
        raise ValueError('rate must be a positive integer in KZT per minute')
    if type(minutes) is not int or not 15 <= minutes <= 360 or minutes % 15:
        raise ValueError('minutes must be 15..360 in steps of 15')

class PricingStrategy(Protocol):
    def calculate(self, rate: int, minutes: int) -> int: ...

@dataclass(frozen=True)
class StandardPricing:
    def calculate(self, rate: int, minutes: int) -> int:
        validate(rate,minutes)
        return rate * minutes

@dataclass(frozen=True)
class DiscountPricing:
    discount_percent: int = 10

    def __post_init__(self):
        if type(self.discount_percent) is not int or not 0 <= self.discount_percent <= 50:
            raise ValueError('discount_percent must be 0..50')

    def calculate(self, rate: int, minutes: int) -> int:
        validate(rate,minutes)
        # Positive integer KZT, half-up rounding; avoid binary float errors.
        return (rate * minutes * (100-self.discount_percent)+50)//100

@dataclass
class BookingService:
    pricing: PricingStrategy

    def calculate_price(self, rate: int, minutes: int) -> int:
        return self.pricing.calculate(rate,minutes)

if __name__=='__main__':
    for pricing in (StandardPricing(),DiscountPricing(10)):
        service=BookingService(pricing)
        print(f'{type(pricing).__name__}: {service.calculate_price(10,60)} KZT')
