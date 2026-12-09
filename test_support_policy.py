"""Regression tests for policy decisions and the optional model boundary."""

import unittest
from unittest.mock import Mock

from chatbot import ChatError, ChatSession, Reply
from prompts import POLICY_GUIDED, system_prompt
from support_policy import ACCOUNT_SUPPORT, OUT_OF_SCOPE, PURCHASE_SUPPORT, REWARD_SUPPORT


class SupportSessionTests(unittest.TestCase):
    def test_reward_threshold_uses_same_rule_for_hours_and_days(self):
        early = ChatSession(POLICY_GUIDED).reply("Etkinlik 23,5 saat önce sona erdi. Ödül nerede?")
        self.assertIn("24 saat dolana kadar bekle", early.text)
        late = ChatSession(POLICY_GUIDED)
        late.reply("Etkinlik ödülüm hesabıma düşmedi.")
        self.assertIn("posta kutunu kontrol et", late.reply("1 gün").text)
        self.assertEqual(late.reply("Oyunu tekrar açtım, posta kutusunu kontrol ettim.").text, REWARD_SUPPORT)

    def test_pending_purchase_and_later_completion(self):
        session = ChatSession(POLICY_GUIDED)
        self.assertIn("beklemede mi", session.reply("Ödeme yaptım ama içerik görünmüyor.").text)
        self.assertIn("tekrar satın alma", session.reply("Henüz onaylanmadı.").text)
        self.assertIn("Doğru mağaza hesabını", session.reply("Şimdi onaylandı.").text)
        reply = session.reply("Doğru mağaza hesabımı kontrol ettim ve oyunu tekrar açtım.")
        self.assertEqual(reply.text, PURCHASE_SUPPORT)

    def test_same_account_already_tried_goes_to_support(self):
        session = ChatSession(POLICY_GUIDED)
        reply = session.reply("Yeni telefonda ilerlemem kayboldu, eski cihazımda Apple ile giriyordum.")
        self.assertIn("Aynı Apple hesabıyla", reply.text)
        self.assertEqual(session.reply("Aynı hesapla giriş yaptım, hâlâ yok.").text, ACCOUNT_SUPPORT)

    def test_sensitive_and_identifier_mentions_skip_classification(self):
        complete = Mock()
        session = ChatSession(POLICY_GUIDED, complete)
        reply = session.reply("Doğrulama kodumu buraya yazayım mı?")
        self.assertIn("burada paylaşma", reply.text)
        reply = session.reply("Oyuncu kimliğimi burada mı paylaşayım?")
        self.assertIn("Ayarlar → Destek", reply.text)
        complete.assert_not_called()

    def test_model_can_select_a_topic_but_cannot_generate_support_text(self):
        complete = Mock(return_value=Reply("purchase", 10, {}, "fixture", "stop", "id"))
        session = ChatSession(POLICY_GUIDED, complete)
        reply = session.reply("Dünkü içerik görünmüyor.")
        self.assertEqual(reply.source, "policy+model")
        self.assertIn("beklemede mi", reply.text)
        complete.return_value = Reply("Şifreni buraya yaz.", 10, {}, "fixture", "stop", "id")
        reply = session.reply("Buna ne dersin?")
        self.assertEqual(reply.source, "policy-fallback")
        self.assertEqual(reply.text, OUT_OF_SCOPE)

    def test_model_outage_falls_back_to_policy_without_losing_the_chat(self):
        session = ChatSession(POLICY_GUIDED, Mock(side_effect=ChatError("offline")))
        self.assertEqual(session.reply("Bir şey danışacağım.").source, "policy-fallback")
        self.assertIn("uygulama mağazası", session.reply("Ücretimi iade edebilir misiniz?").text)

    def test_original_prompt_mode_preserves_message_order(self):
        complete = Mock(return_value=Reply("Deneme", 10, {}, "fixture", "stop", "id"))
        session = ChatSession("baseline", complete)
        session.reply("İlk soru")
        session.reply("İkinci soru")
        self.assertEqual(complete.call_args.args[0], [
            {"role": "system", "content": system_prompt("baseline")},
            {"role": "user", "content": "İlk soru"},
            {"role": "assistant", "content": "Deneme"},
            {"role": "user", "content": "İkinci soru"},
        ])


if __name__ == "__main__":
    unittest.main()
