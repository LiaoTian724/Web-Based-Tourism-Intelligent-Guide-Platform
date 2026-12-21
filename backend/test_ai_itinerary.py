import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import guide
from .ai_itinerary import validated_plan
from .models import AIItineraryDraft, Attraction, Category, GuideExchange, Itinerary
from .planner import walk_minutes


class AIItineraryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        """在测试库内创建两个账户和含中英文别名的景点。"""
        cls.url = reverse("ai-itinerary")
        cls.user = get_user_model().objects.create_user(username="owner")
        cls.other = get_user_model().objects.create_user(username="other")
        cls.a, cls.b, cls.c = [
            Attraction.objects.create(
                slug=slug, name=name, name_en=english, category=Category.HISTORY,
                latitude=Decimal("22.190000"), longitude=Decimal(lng), address=f"{name}附近",
            )
            for slug, name, english, lng in [
                ("a", "妈阁庙", "A-Ma Temple", "113.530000"),
                ("b", "郑家大屋", "Mandarin's House", "113.537000"),
                ("c", "议事亭前地", "Senado Square", "113.541000"),
            ]
        ]
        Attraction.objects.create(
            slug="hidden", name="已下架景点", category=Category.CULTURE,
            latitude=22, longitude=113, enabled=False,
        )

    def setUp(self):
        """模拟配置与模型回复，并阻止意外创建真实网络连接。"""
        self.client.force_login(self.user)
        self.enterContext(patch.object(guide, "build_opener", side_effect=AssertionError("禁止联网")))
        self.configured = self.enterContext(patch.object(guide, "ark_configured", return_value=True))
        self.answer = self.enterContext(patch.object(guide, "ark_answer"))
        self.stops = [
            {"name": "妈阁庙", "minutes": 15, "reason": "了解海洋文化"},
            {"name": "郑家大屋", "minutes": 15},
        ]
        self.answer.return_value = json.dumps({"stops": self.stops})

    def generate(self, **fields):
        """按页面将使用的 JSON 格式请求草案。"""
        return self.client.post(self.url, {"budget_minutes": 120, **fields}, content_type="application/json")

    def test_login_and_method_required(self):
        """拒绝游客访问和未支持的请求方法。"""
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.generate().status_code, 401)
        self.answer.assert_not_called()

    def test_bad_inputs_cost_nothing(self):
        """请求格式、时间、兴趣或文本无效时不调用模型也不消耗额度。"""
        for raw in ["{", "[]", "null", "{}", '{"budget_minutes":true}']:
            with self.subTest(raw=raw):
                self.assertEqual(self.client.post(self.url, raw, content_type="application/json").status_code, 400)
        for fields in [
            {"budget_minutes": value} for value in (29, 481, 30.5, "100", None)
        ] + [
            {"interests": "history"}, {"interests": ["souvenir"]}, {"interests": [None]},
            {"request": 5}, {"request": "游" * 301}, {"request": "\ud800"}, {"request": "a\x00b"},
        ]:
            with self.subTest(fields=fields):
                self.assertEqual(self.generate(**fields).status_code, 400)
        self.configured.return_value = False
        self.assertEqual(self.generate().status_code, 503)
        self.assertFalse(AIItineraryDraft.objects.exists())
        self.answer.assert_not_called()

    def test_generation_and_history_contract(self):
        """验证模型输入、目录匹配、路线核算、本人草案持久化及历史响应。"""
        self.answer.return_value = '```json\n' + json.dumps({"stops": [
            {**self.stops[0], "name": "Ａ-Ma  TEMPLE", "walk_minutes": 999},
            self.stops[1], {"name": "Senado Square", "minutes": 10},
        ], "navigation_url": "https://example.org", "estimated_minutes": 1}) + '\n```'
        response = self.generate(request="  轻松步行  ", interests=["history", "photography"])
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["request"], "轻松步行")
        self.assertEqual(data["budget_minutes"], 120)
        self.assertFalse(data["has_unverified"])
        self.assertEqual([s["attraction_id"] for s in data["stops"]], [self.a.pk, self.b.pk, self.c.pk])
        self.assertEqual([s["name"] for s in data["stops"]], ["妈阁庙", "郑家大屋", "议事亭前地"])
        self.assertTrue(all(s["verified"] for s in data["stops"]))
        ab, bc = walk_minutes(self.a, self.b), walk_minutes(self.b, self.c)
        self.assertEqual([s["walk_minutes"] for s in data["stops"]], [0, ab, bc])
        self.assertEqual(data["estimated_minutes"], 40 + ab + bc)
        link = urlsplit(data["navigation_url"])
        self.assertEqual(link.netloc, "www.google.com")
        self.assertEqual(parse_qs(link.query), {
            "api": ["1"], "travelmode": ["walking"], "origin": ["22.190000,113.530000"],
            "waypoints": ["22.190000,113.537000"], "destination": ["22.190000,113.541000"],
        })
        system, user = self.answer.call_args.args[0]
        self.assertIn("妈阁庙", system["content"])
        self.assertNotIn("已下架景点", system["content"])
        self.assertEqual(json.loads(user["content"]), {
            "预算分钟": 120, "兴趣": ["历史建筑", "摄影打卡"], "额外偏好": "轻松步行",
        })
        self.assertEqual(self.user.ai_itinerary_drafts.get().pk, data["id"])
        self.assertFalse(Itinerary.objects.exists())
        self.assertFalse(GuideExchange.objects.exists())
        self.configured.return_value = False
        self.assertEqual(self.client.get(self.url).json()["items"], [data])
        self.answer.assert_called_once()

    def test_catalogue_rechecked_after_reservation(self):
        """确认模型调用前已预留额度，等待期间下架的景点不会生成导航。"""
        def reply(messages):
            """模拟生成过程中景点被停用。"""
            self.assertIn(self.a.name, messages[0]["content"])
            self.assertIsNone(self.user.ai_itinerary_drafts.get().result)
            Attraction.objects.filter(pk=self.a.pk).update(enabled=False)
            return self.answer.return_value

        self.answer.side_effect = reply
        data = self.generate().json()
        self.assertFalse(data["stops"][0]["verified"])
        self.assertIsNone(data["stops"][1]["walk_minutes"])
        self.assertEqual(data["navigation_url"], "")

    def test_unknown_stop_breaks_both_legs(self):
        """站外建议只能搜索，忽略伪造的核验结果、时间与链接，后续已知路段照常核算。"""
        self.answer.return_value = json.dumps({"stops": [
            self.stops[0],
            {"name": "小店 & 茶", "minutes": 10, "verified": True, "attraction_id": self.c.pk,
             "walk_minutes": 3, "map_url": "https://example.org", "latitude": 22, "longitude": 113},
            self.stops[1], {"name": "议事亭前地", "minutes": 10},
        ]})
        data = self.generate().json()
        self.assertTrue(data["has_unverified"])
        self.assertTrue(data["warning"])
        self.assertEqual(data["navigation_url"], "")
        stop = data["stops"][1]
        self.assertFalse(stop["verified"])
        self.assertIsNone(stop["attraction_id"])
        self.assertNotIn("latitude", stop)
        link = urlsplit(stop["map_url"])
        self.assertEqual(link.path, "/maps/search/")
        self.assertEqual(parse_qs(link.query)["query"], ["小店 & 茶 澳门"])
        bc = walk_minutes(self.b, self.c)
        self.assertEqual([s["walk_minutes"] for s in data["stops"]], [0, None, None, bc])
        self.assertEqual(data["estimated_minutes"], 50 + bc)

    def test_ambiguous_and_disabled_names(self):
        """重名或下架景点不能直接核验，未知路段不能填入步行分钟。"""
        Attraction.objects.filter(pk=self.c.pk).update(name_en="A-Ma Temple")
        self.answer.return_value = json.dumps({"stops": [
            {"name": "A-Ma Temple", "minutes": 15}, {"name": "已下架景点", "minutes": 15},
        ]})
        data = self.generate(budget_minutes=30, request="游" * 300).json()
        self.assertEqual(data["navigation_url"], "")
        for stop in data["stops"]:
            self.assertFalse(stop["verified"])
            self.assertIsNone(stop["walk_minutes"])

    def test_invalid_stops(self):
        """逐项拒绝无效结构、站点数量、脏数据及同一景点的不同别名。"""
        first, second = self.stops
        cases = [
            None, [], [first], [first] * 5, [first, None], [first, first],
            [first, {"name": "A-Ma Temple", "minutes": 20}],
            [{"name": "Cafe A", "minutes": 10}, {"name": "ＣＡＦＥ a", "minutes": 10}],
            [first, {**second, "reason": []}],
        ]
        cases.extend([first, {**second, "minutes": v}] for v in (True, 4, 181, 5.5, "15", None))
        cases.extend([first, {**second, "name": v}] for v in (" ", None, "\udfff", "点" * 161))
        for stops in cases:
            with self.subTest(stops=stops), self.assertRaises(ValueError):
                validated_plan(json.dumps({"stops": stops}), 480)

    def test_budget_includes_walking(self):
        """总时长恰好达到预算可以返回，少一分钟则拒绝整条路线。"""
        budget = 30 + walk_minutes(self.a, self.b)
        self.assertEqual(self.generate(budget_minutes=budget).status_code, 200)
        with self.assertLogs("backend.ai_itinerary", level="WARNING"):
            self.assertEqual(self.generate(budget_minutes=budget - 1).status_code, 502)
        self.assertEqual(len(self.client.get(self.url).json()["items"]), 1)

    def test_failed_requests_release_pending_lock(self):
        """服务异常和无效输出计入额度、隐藏内部错误，允许立即重试。"""
        self.answer.side_effect = [guide.GuideError("内部错误"), TimeoutError(), "坏数据", "[]", self.answer.return_value]
        with self.assertLogs("backend.ai_itinerary", level="WARNING"):
            for _ in range(4):
                response = self.generate()
                self.assertEqual(response.status_code, 502)
                self.assertNotIn("内部错误", response.json()["error"])
        self.assertEqual(AIItineraryDraft.objects.filter(result={}).count(), 4)
        self.assertEqual(self.generate().status_code, 200)
        self.assertEqual(len(self.client.get(self.url).json()["items"]), 1)

    def test_save_failure_marks_draft_failed(self):
        """持久化异常后不把空草案当成有效结果。"""
        draft = AIItineraryDraft.objects.create(user=self.user, budget_minutes=120, request_text="")
        with patch.object(guide, "reserve_ai", return_value=draft), self.assertLogs(
            "backend.ai_itinerary", level="WARNING",
        ), patch.object(draft, "save", side_effect=OperationalError("database is locked")):
            self.assertEqual(self.generate().status_code, 503)
        draft.refresh_from_db()
        self.assertEqual(draft.result, {})

    def test_database_unavailable(self):
        """预留或失败标记无法写入时返回可重试错误，历史不展示处理中记录。"""
        with patch.object(guide, "reserve_ai", side_effect=OperationalError()):
            self.assertEqual(self.generate().status_code, 503)
        self.answer.assert_not_called()
        self.answer.side_effect = TimeoutError()
        with patch("django.db.models.query.QuerySet.update", side_effect=OperationalError()), self.assertLogs(
            "backend.ai_itinerary", level="WARNING",
        ):
            self.assertEqual(self.generate().status_code, 503)
        self.assertEqual(self.client.get(self.url).json()["items"], [])

    def test_recent_history_is_private(self):
        """历史最多八条，排除其他用户、未完成和失败记录，并按完成草案的创建时间倒序返回。"""
        result = validated_plan(self.answer.return_value, 120)
        for i in range(10):
            AIItineraryDraft.objects.create(user=self.user, budget_minutes=120, request_text=str(i), result=result)
        for owner, value in [(self.other, result), (self.user, None), (self.user, {})]:
            AIItineraryDraft.objects.create(user=owner, budget_minutes=120, request_text="隐藏", result=value)
        items = self.client.get(self.url).json()["items"]
        self.assertEqual([item["request"] for item in items], [str(i) for i in range(9, 1, -1)])
        self.answer.assert_not_called()

    def test_shared_quota_and_expiry(self):
        """导览和行程共同计入个人及全站额度，过期记录不计入。"""
        GuideExchange.objects.bulk_create([
            GuideExchange(user=self.user, question="导览", answer="完成") for _ in range(11)
        ])
        self.assertEqual(self.generate().status_code, 200)
        self.assertEqual(self.generate().status_code, 429)
        self.assertEqual(self.client.post(reverse("guide"), {"question": "导览"}, content_type="application/json").status_code, 429)
        GuideExchange.objects.update(created_at=timezone.now() - timedelta(hours=25))
        GuideExchange.objects.bulk_create([
            GuideExchange(user=self.other, question="导览", answer="完成") for _ in range(59)
        ])
        self.assertEqual(self.generate().status_code, 429)
        self.answer.assert_called_once()

    def test_pending_requests_block_generation(self):
        """近期未完成的导览或草案会阻止重复请求，超时后可以再次生成。"""
        GuideExchange.objects.create(user=self.user, question="导览")
        self.assertEqual(self.generate().status_code, 429)
        GuideExchange.objects.all().delete()
        draft = AIItineraryDraft.objects.create(user=self.user, budget_minutes=120, request_text="未完成")
        self.assertEqual(self.generate().status_code, 429)
        self.answer.assert_not_called()
        AIItineraryDraft.objects.filter(pk=draft.pk).update(created_at=timezone.now() - timedelta(seconds=60))
        self.assertEqual(self.generate().status_code, 200)
