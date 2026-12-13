import unittest

from kit.handwriting import build_tree, route_intent, run_agent


class IntentTests(unittest.TestCase):
    def test_routes_and_falls_back(self):
        labels = {"order": ["订单"], "refund": ["退款"]}
        self.assertEqual(route_intent("查订单", labels)["intent"], "order")
        self.assertEqual(route_intent("", labels)["reason"], "empty")
        self.assertEqual(route_intent("账户不对", labels)["reason"], "no_match")
        self.assertEqual(route_intent("订单退款", labels)["reason"], "ambiguous")
        self.assertEqual(route_intent("不要退款", labels)["reason"], "negated")
        self.assertEqual(route_intent("退款规则是什么，我不要退款", labels)["reason"], "negated")
        self.assertEqual(route_intent("hello", {"x": [""]})["reason"], "no_match")


class AgentTests(unittest.TestCase):
    def test_tool_result_is_paired_and_reaches_next_model_call(self):
        seen = []

        def model(messages):
            seen.append(messages)
            if not messages:
                return {"tool_call": {"id": "call-1", "name": "lookup", "arguments": {"q": "a"}}}
            return {"final": "done"}

        result = run_agent(model, {"lookup": lambda args: args["q"]}, {"lookup"}, max_steps=2)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(seen[1][1], {"role": "tool", "tool_call_id": "call-1", "result": "a"})

    def test_denial_prevents_handler_and_records_attempt(self):
        effects = []
        call = {"tool_call": {"id": "c", "name": "write", "arguments": {}}}
        result = run_agent(lambda _: call, {"write": lambda args: effects.append(args)}, set(), max_steps=2)
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["trace"], [{"tool": "write", "status": "denied"}])
        self.assertEqual(effects, [])

    def test_budget_stops_unbounded_tool_calls(self):
        calls = []

        def model(messages):
            return {"tool_call": {"id": str(len(messages)), "name": "read", "arguments": {}}}

        result = run_agent(model, {"read": lambda _: calls.append(1)}, {"read"}, max_steps=3)
        self.assertEqual(result["status"], "steps_exhausted")
        self.assertEqual(len(calls), 3)

    def test_invalid_calls_and_exception(self):
        bad = {"tool_call": {"id": "c", "name": "x", "arguments": []}}
        self.assertEqual(run_agent(lambda _: bad, {}, set(), max_steps=1)["status"], "invalid_model_output")
        call = {"tool_call": {"id": "c", "name": "x", "arguments": {}}}

        def fail(_):
            raise RuntimeError("private detail")

        result = run_agent(lambda _: call, {"x": fail}, {"x"}, max_steps=1)
        self.assertEqual(result["status"], "tool_error")
        self.assertNotIn("private detail", repr(result))
        with self.assertRaises(ValueError):
            run_agent(lambda _: {}, {}, set(), max_steps=0)


class TreeTests(unittest.TestCase):
    def test_parent_can_arrive_after_child_and_preserves_order(self):
        rows = [{"id": "b", "parent_id": "a"}, {"id": "a", "parent_id": None},
                {"id": "c", "parent_id": "a"}, {"id": "d", "parent_id": None}]
        self.assertEqual(build_tree(rows), [{"id": "a", "parent_id": None, "children": [
            {"id": "b", "parent_id": "a", "children": []},
            {"id": "c", "parent_id": "a", "children": []}]},
            {"id": "d", "parent_id": None, "children": []}])
        self.assertEqual(build_tree([]), [])

    def test_business_fields_survive_and_input_is_unchanged(self):
        rows = [{"id": "a", "parent_id": None, "name": "根", "metadata": {"kind": "folder"}},
                {"id": "b", "parent_id": "a", "name": "子", "rank": 3}]
        tree = build_tree(rows)
        self.assertEqual(tree[0]["name"], "根")
        self.assertEqual(tree[0]["metadata"], {"kind": "folder"})
        self.assertEqual(tree[0]["children"][0]["name"], "子")
        self.assertEqual(tree[0]["children"][0]["rank"], 3)
        self.assertNotIn("children", rows[0])

    def test_duplicate_orphan_and_cycle_are_rejected(self):
        cases = [
            [{"id": "a", "parent_id": None}, {"id": "a", "parent_id": None}],
            [{"id": "a", "parent_id": "missing"}],
            [{"id": "a", "parent_id": "b"}, {"id": "b", "parent_id": "a"}],
            [{"id": "a", "parent_id": "a"}],
        ]
        for rows in cases:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                build_tree(rows)


if __name__ == "__main__":
    unittest.main()
