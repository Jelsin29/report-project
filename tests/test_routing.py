import unittest

from campus_waste.models import BinState
from campus_waste.routing import plan_collection_route, shortest_path
from campus_waste.topology import build_north_campus_model


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.model = build_north_campus_model()

    def test_shortest_path_uses_internal_graph(self):
        distance, path = shortest_path(self.model, "service_yard", "consolidation")
        self.assertEqual(path[0], "service_yard")
        self.assertEqual(path[-1], "consolidation")
        self.assertGreater(distance, 300)

    def test_route_ends_at_consolidation(self):
        states = {bin.id: BinState(bin, bin.capacity_l * 0.8) for bin in self.model.bins}
        route = plan_collection_route(self.model, states, threshold=0.72)
        self.assertGreater(route.collected_liters, 0)
        self.assertEqual(route.path[-1], self.model.consolidation_node)
        self.assertTrue(route.stops)
        self.assertGreater(route.travel_minutes, 0)
        self.assertGreater(route.service_minutes, 0)
        self.assertGreater(route.total_minutes, route.travel_minutes)


if __name__ == "__main__":
    unittest.main()
