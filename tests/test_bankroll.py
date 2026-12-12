"""bankroll_seat.with_bankroll: la caja limitada corta la plaza el día anterior a la eval que no se puede pagar (2026-12-12)."""
import sys, unittest
import numpy as np
from tests._util import MINE

sys.path.insert(0, str(MINE))
from bankroll_seat import with_bankroll  # noqa: E402


class Bankroll(unittest.TestCase):
    def test_enough_cash_keeps_the_whole_path(self):
        flow = np.array([-150.0, 0.0, -150.0, 0.0, 900.0, -150.0])
        net, ruin, need = with_bankroll(flow, 1000.0)
        self.assertEqual((net, ruin, need), (450.0, False, 300.0))

    def test_ruin_stops_before_the_eval_that_cannot_be_paid(self):
        flow = np.array([-150.0, -150.0, -150.0, 2000.0])
        net, ruin, need = with_bankroll(flow, 400.0)          # la tercera eval deja la caja en -50: no se compra y el cobro posterior no existe
        self.assertEqual((net, ruin, need), (-300.0, True, 300.0))

    def test_exact_cash_is_not_ruin_and_first_day_ruin_spends_nothing(self):
        self.assertEqual(with_bankroll(np.array([-150.0, -150.0]), 300.0)[:2], (-300.0, False))
        self.assertEqual(with_bankroll(np.array([-150.0, 500.0]), 100.0), (0.0, True, 0.0))


if __name__ == "__main__":
    unittest.main()
