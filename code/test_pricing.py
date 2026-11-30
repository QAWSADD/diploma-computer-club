import unittest
from pricing_strategy import BookingService,StandardPricing,DiscountPricing

class PricingChecks(unittest.TestCase):
    def test_standard(self):self.assertEqual(BookingService(StandardPricing()).calculate_price(10,60),600)
    def test_discount(self):self.assertEqual(BookingService(DiscountPricing(10)).calculate_price(10,60),540)
    def test_half_up(self):self.assertEqual(DiscountPricing(10).calculate(1,15),14)
    def test_injected_strategy(self):
        class EventPricing:
            def calculate(self,rate,minutes):return 500
        self.assertEqual(BookingService(EventPricing()).calculate_price(10,60),500)
    def test_validation(self):
        for pricing in (StandardPricing(),DiscountPricing()):
            for rate,minutes in [(0,60),(10,0),(10,16),(10,375),(True,60)]:
                with self.assertRaises(ValueError):pricing.calculate(rate,minutes)
        with self.assertRaises(ValueError):DiscountPricing(101)

if __name__=='__main__':unittest.main(verbosity=2)
