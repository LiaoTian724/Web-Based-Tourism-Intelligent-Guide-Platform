from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .guide import GuideError, guide_context
from .models import AIItineraryDraft, GuideExchange, GuideSession


class GuideAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        """在测试数据库中创建两个独立账号，用于检查会话归属和共享额度。"""
        User = get_user_model()
        cls.user = User.objects.create_user(username="guide-owner")
        cls.other = User.objects.create_user(username="guide-visitor")
        cls.session = GuideSession.objects.create(user=cls.user, title="新对话")
        cls.sessions_url = reverse("guide-sessions")
        cls.guide_url = reverse("guide")

    def setUp(self):
        """默认登录会话所有者，并替换配置检查和 Ark 调用，避免依赖密钥或访问外部服务。"""
        self.client.force_login(self.user)
        self.configured = self.enterContext(patch("backend.guide.ark_configured", return_value=True))
        self.answer = self.enterContext(patch("backend.guide.ark_answer", return_value="模拟导览回复"))

    def ask(self, question="大三巴牌坊的历史是什么？", **fields):
        """以 JSON 提交问题，可通过 session 指定会话，也可省略以验证默认会话行为。"""
        return self.client.post(
            self.guide_url, {"question": question, **fields}, content_type="application/json"
        )

    def test_anonymous_access_requires_login(self):
        """确认访客不能读取会话或历史，也不能创建会话或提交问题。"""
        self.client.logout()
        for url in (self.sessions_url, self.guide_url):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 401)
                response = self.client.post(url, {"question": "澳门"}, content_type="application/json")
                self.assertEqual(response.status_code, 401)
        self.answer.assert_not_called()

    def test_sessions_are_private_and_sorted_by_last_update(self):
        """验证会话列表只含本人的编号和标题，并按更新时间而非创建顺序排列。"""
        GuideSession.objects.create(user=self.other, title="其他账号的会话")
        older = GuideSession.objects.create(user=self.user, title="氹仔旧城")
        GuideSession.objects.filter(pk=older.pk).update(updated_at=timezone.now() - timedelta(days=1))
        response = self.client.get(self.sessions_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"items": [
            {"id": self.session.pk, "title": "新对话"},
            {"id": older.pk, "title": "氹仔旧城"},
        ]})

    def test_foreign_and_missing_sessions_are_not_accessible(self):
        """请求他人的会话和不存在的会话都返回 404，不能读取或追加问答。"""
        foreign = GuideSession.objects.create(user=self.other, title="私人会话")
        for session_id in (foreign.pk, foreign.pk + 1):
            with self.subTest(session=session_id):
                response = self.client.get(self.guide_url, {"session": session_id})
                self.assertEqual(response.status_code, 404)
                self.assertEqual(self.ask(session=session_id).status_code, 404)
        self.assertFalse(GuideExchange.objects.exists())
        self.answer.assert_not_called()

    def test_create_session_and_enforce_limit(self):
        """第 40 个会话可以创建，再次创建时应拒绝并保留原来的会话。"""
        GuideSession.objects.bulk_create([
            GuideSession(user=self.user, title=f"对话 {i}") for i in range(38)
        ])
        response = self.client.post(self.sessions_url, {}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        session = GuideSession.objects.get(pk=response.json()["id"], user=self.user)
        self.assertEqual(response.json(), {"id": session.pk, "title": "新对话"})
        self.assertEqual(session.title, "新对话")
        response = self.client.post(self.sessions_url, {}, content_type="application/json")
        self.assertEqual(response.status_code, 429)
        self.assertEqual(self.user.guide_sessions.count(), 40)
        self.assertEqual(len(self.client.get(self.sessions_url).json()["items"]), 40)

    def test_invalid_json_and_non_object_bodies(self):
        """两个接口都应拒绝格式错误或顶层不是对象的 JSON。"""
        for url in (self.guide_url, self.sessions_url):
            for body in ('{"question":', "[]", "null"):
                with self.subTest(url=url, body=body):
                    response = self.client.post(url, body, content_type="application/json")
                    self.assertEqual(response.status_code, 400)
        self.assertEqual(self.user.guide_sessions.count(), 1)
        self.answer.assert_not_called()

    def test_invalid_questions_do_not_reserve_quota(self):
        """空白、非字符串和超过 400 字的问题不应调用模型或占用额度。"""
        for question in ("", "  \n ", None, 123, "澳" * 401):
            with self.subTest(question=question):
                self.assertEqual(self.ask(question).status_code, 400)
        self.assertFalse(GuideExchange.objects.exists())
        self.answer.assert_not_called()

    def test_missing_configuration(self):
        """缺少 Ark 配置时返回 503，且不创建问答记录。"""
        self.configured.return_value = False
        self.assertEqual(self.ask().status_code, 503)
        self.assertFalse(GuideExchange.objects.exists())
        self.answer.assert_not_called()

    def test_first_question_sets_title_and_saves_exchange(self):
        """验证 400 字边界、首行标题截断、更新时间以及保存后读回的问答内容。"""
        first_line = "澳" * 80
        question = first_line + "\n" + "门" * 319
        previous = timezone.now() - timedelta(days=1)
        GuideSession.objects.filter(pk=self.session.pk).update(updated_at=previous)
        response = self.ask(question, session=self.session.pk)
        self.assertEqual(response.status_code, 200)
        self.answer.assert_called_once_with([
            {"role": "system", "content": guide_context()},
            {"role": "user", "content": question},
        ])
        turn = GuideExchange.objects.get(user=self.user, session=self.session)
        self.assertEqual((turn.question, turn.answer), (question, "模拟导览回复"))
        self.session.refresh_from_db()
        self.assertEqual(self.session.title, first_line[:70])
        self.assertGreater(self.session.updated_at, previous)
        saved = {"id": turn.pk, "question": question, "answer": turn.answer}
        self.assertEqual(response.json(), {
            **saved, "session": {"id": self.session.pk, "title": first_line[:70]},
        })
        history = self.client.get(self.guide_url, {"session": self.session.pk})
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json(), {"items": [saved]})

    def test_first_success_creates_missing_session(self):
        """无会话时首次成功提问会建会话，随后省略编号的提问沿用原会话和标题。"""
        self.client.force_login(self.other)
        response = self.ask("  澳门历史探索\n从哪里开始？  ")
        self.assertEqual(response.status_code, 200)
        session = self.other.guide_sessions.get()
        self.assertEqual(response.json()["session"], {"id": session.pk, "title": "澳门历史探索"})
        self.assertEqual(self.ask("附近还有什么？").status_code, 200)
        session.refresh_from_db()
        self.assertEqual(session.title, "澳门历史探索")
        self.assertEqual(session.exchanges.count(), 2)

    def test_history_window_and_prompt_context(self):
        """历史只展示最近 30 轮有效问答，模型只接收同一会话最近 4 轮的正序消息。"""
        other_session = GuideSession.objects.create(user=self.user, title="另一段对话")
        turns = [
            GuideExchange(user=self.user, session=self.session, question=f"问题{i}", answer=f"回答{i}")
            for i in range(32)
        ]
        GuideExchange.objects.bulk_create(turns)
        # 把历史移到额度统计窗口之前，以便继续提问。
        self.session.exchanges.update(created_at=timezone.now() - timedelta(days=2))
        GuideExchange.objects.create(user=self.user, session=other_session, question="其他", answer="其他")
        GuideExchange.objects.create(user=self.user, session=self.session, question="失败", answer="")
        pending = GuideExchange.objects.create(user=self.user, session=self.session, question="未完成")
        GuideExchange.objects.filter(pk=pending.pk).update(created_at=timezone.now() - timedelta(minutes=1))
        response = self.client.get(self.guide_url, {"session": self.session.pk})
        self.assertEqual(response.json()["items"], [
            {"id": turn.pk, "question": turn.question, "answer": turn.answer} for turn in turns[-30:]
        ])
        self.assertEqual(self.ask("继续", session=self.session.pk).status_code, 200)
        messages = [{"role": "system", "content": guide_context()}]
        for turn in turns[-4:]:
            messages.append({"role": "user", "content": turn.question})
            messages.append({"role": "assistant", "content": turn.answer})
        messages.append({"role": "user", "content": "继续"})
        self.answer.assert_called_once_with(messages)

    def test_provider_failure_is_sanitized_and_allows_retry(self):
        """模型失败后保留失败记录，不泄露异常内容，不创建空会话，也不阻塞立即重试。"""
        self.client.force_login(self.other)
        self.answer.side_effect = GuideError("模拟内部错误详情")
        with self.assertLogs("backend.guide", level="WARNING"):
            response = self.ask()
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("模拟内部错误详情", response.json()["error"])
        self.assertEqual(self.other.guide_exchanges.get().answer, "")
        self.assertFalse(self.other.guide_sessions.exists())
        self.answer.side_effect = None
        self.assertEqual(self.ask().status_code, 200)

    def test_personal_quota_is_shared_and_rolls_over(self):
        """导览和行程合计达到 12 次后拒绝请求，超过 24 小时的记录不再占用额度。"""
        GuideExchange.objects.bulk_create([
            GuideExchange(user=self.user, question="测试", answer="回复") for _ in range(11)
        ])
        draft = AIItineraryDraft.objects.create(user=self.user, request_text="测试", budget_minutes=60, result={})
        self.assertEqual(self.ask().status_code, 429)
        self.answer.assert_not_called()
        self.assertEqual(self.user.guide_exchanges.count(), 11)
        AIItineraryDraft.objects.filter(pk=draft.pk).update(created_at=timezone.now() - timedelta(hours=25))
        self.assertEqual(self.ask().status_code, 200)

    def test_global_quota_is_shared_across_accounts(self):
        """全站第 60 次请求可成功，达到上限后其他仍有个人额度的账号也不能继续请求。"""
        GuideExchange.objects.bulk_create([
            GuideExchange(user=self.other, question="测试", answer="回复") for _ in range(58)
        ])
        AIItineraryDraft.objects.create(user=self.other, request_text="测试", budget_minutes=60, result={})
        self.assertEqual(self.ask().status_code, 200)
        self.assertEqual(self.ask().status_code, 429)
        self.answer.assert_called_once()
        self.assertEqual(self.user.guide_exchanges.count(), 1)

    def test_pending_requests_block_only_for_45_seconds(self):
        """两类未完成请求都应阻止同一用户重复提交，超过 45 秒后允许再次提问。"""
        pending = GuideExchange.objects.create(user=self.user, session=self.session, question="未完成")
        self.assertEqual(self.ask().status_code, 429)
        expired = timezone.now() - timedelta(seconds=46)
        GuideExchange.objects.filter(pk=pending.pk).update(created_at=expired)
        draft = AIItineraryDraft.objects.create(user=self.user, request_text="未完成", budget_minutes=60)
        self.assertEqual(self.ask().status_code, 429)
        self.answer.assert_not_called()
        AIItineraryDraft.objects.filter(pk=draft.pk).update(created_at=expired)
        self.assertEqual(self.ask().status_code, 200)

    def test_locked_reservation_does_not_call_provider(self):
        """模拟 SQLite 写锁冲突，确认接口返回可重试的错误且没有调用 Ark。"""
        with patch.object(GuideExchange.objects, "create", side_effect=OperationalError("database is locked")):
            response = self.ask()
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("locked", response.json()["error"])
        self.answer.assert_not_called()
