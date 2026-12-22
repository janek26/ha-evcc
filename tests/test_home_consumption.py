"""Tests for whole-home power and energy."""

import unittest

from custom_components.evcc_intg.home_consumption import HomeEnergy, total_home_power


class TotalHomePowerTest(unittest.TestCase):
    def test_house_and_all_active_loadpoints(self):
        data = {"homePower": 870, "loadpoints": [
            {"chargePower": 4800}, {"chargePower": 1200.5}, {"disabled": True, "chargePower": 500},
        ]}
        self.assertEqual(total_home_power(data), 6870.5)
        self.assertEqual(data["homePower"], 870)

    def test_no_charging(self):
        self.assertEqual(total_home_power({"homePower": 405, "loadpoints": []}), 405)
        self.assertEqual(total_home_power({"homePower": 0, "loadpoints": [{"chargePower": 0}]}), 0)

    def test_signed_power_cannot_make_consumption_negative(self):
        self.assertEqual(total_home_power({"homePower": 800, "loadpoints": [{"chargePower": -300}]}), 500)
        self.assertEqual(total_home_power({"homePower": 200, "loadpoints": [{"chargePower": -300}]}), 0)

    def test_partial_or_invalid_snapshot(self):
        for data in ({}, {"homePower": 700}, {"loadpoints": []},
                     {"homePower": 700, "loadpoints": [None]},
                     {"homePower": 700, "loadpoints": [{"chargePower": 300}, {}]}):
            with self.subTest(data=data):
                self.assertIsNone(total_home_power(data))
        for invalid in (None, True, "1000", float("inf"), float("nan")):
            with self.subTest(invalid=invalid):
                self.assertIsNone(total_home_power({"homePower": invalid, "loadpoints": []}))
                self.assertIsNone(total_home_power({"homePower": 0, "loadpoints": [{"chargePower": invalid}]}))


class HomeEnergyTest(unittest.TestCase):
    def test_previous_power_applies_until_next_sample(self):
        energy = HomeEnergy()
        energy.sample(3600, 0, 120)
        energy.sample(7200, 60, 120)
        energy.sample(7200, 60, 120)
        energy.sample(0, 90, 120)
        energy.sample(0, 100, 120)
        self.assertAlmostEqual(energy.kwh, 0.12)

    def test_missing_data_and_long_gaps_do_not_invent_energy(self):
        energy = HomeEnergy()
        for watts, now in [(3600, 0), (None, 30), (3600, 60), (3600, 900), (0, 910)]:
            energy.sample(watts, now, 120)
        self.assertAlmostEqual(energy.kwh, 0.01)

    def test_restored_counter_and_charger_reset(self):
        energy = HomeEnergy(kwh=25.5)
        for now, meter in [(5000, 123), (5060, 0)]:
            point = {"chargePower": 2400, "chargeTotalImport": meter}
            energy.sample(total_home_power({"homePower": 600, "loadpoints": [point]}), now, 120)
        self.assertAlmostEqual(energy.kwh, 25.55)
