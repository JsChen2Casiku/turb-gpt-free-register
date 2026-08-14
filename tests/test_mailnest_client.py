# -*- coding: utf-8 -*-
import unittest
from unittest.mock import Mock, patch

from core import mailnest_client


class MailNestClientTests(unittest.TestCase):
    def setUp(self):
        mailnest_client._CONTEXT_CACHE.clear()

    def test_pick_account_requires_api_key(self):
        with patch.object(mailnest_client._email_cfg, "MAIL_NEST_API_KEY", "", create=True):
            with self.assertRaisesRegex(mailnest_client.MailNestClientError, "MailNest API Key"):
                mailnest_client.pick_account()

    @patch("core.mailnest_client.requests.request")
    def test_pick_account_buys_mailbox_with_project_code(self, request):
        response = Mock(status_code=200)
        response.json.return_value = {"code": "00000", "data": [{"email": "fresh@mailnest.test"}]}
        request.return_value = response

        with patch.object(mailnest_client._email_cfg, "MAIL_NEST_API_KEY", "key-123", create=True), patch.object(
            mailnest_client._email_cfg, "MAIL_NEST_PROJECT_CODE", "chatgpt001", create=True
        ), patch.object(mailnest_client._email_cfg, "MAIL_NEST_MAILBOX_TYPE", "temporary", create=True):
            account = mailnest_client.pick_account()

        self.assertEqual(account.email, "fresh@mailnest.test")
        self.assertEqual(account.mailbox_type, "temporary")
        self.assertIs(mailnest_client.get_account_context("fresh@mailnest.test"), account)
        request.assert_called_once()
        self.assertEqual(request.call_args.args[1], "https://mailnest.top/api/v1/email/temporary/buy")
        kwargs = request.call_args.kwargs
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer key-123")
        self.assertEqual(kwargs["json"], {"project_code": "chatgpt001", "count": 1})

    @patch("core.mailnest_client.requests.request")
    def test_pick_account_buys_exclusive_mailbox_without_project_code(self, request):
        response = Mock(status_code=200)
        response.json.return_value = {"code": "00000", "data": [{"email": "exclusive@mailnest.test"}]}
        request.return_value = response

        with patch.object(mailnest_client._email_cfg, "MAIL_NEST_API_KEY", "key-123", create=True), patch.object(
            mailnest_client._email_cfg, "MAIL_NEST_PROJECT_CODE", "", create=True
        ), patch.object(mailnest_client._email_cfg, "MAIL_NEST_MAILBOX_TYPE", "exclusive", create=True):
            account = mailnest_client.pick_account()

        self.assertEqual(account.email, "exclusive@mailnest.test")
        self.assertEqual(account.project_code, "")
        self.assertEqual(account.mailbox_type, "exclusive")
        self.assertEqual(request.call_args.args[1], "https://mailnest.top/api/v1/email/exclusive/buy")
        self.assertEqual(request.call_args.kwargs["json"], {"count": 1})

    def test_pick_account_rejects_invalid_mailbox_type(self):
        with patch.object(mailnest_client._email_cfg, "MAIL_NEST_API_KEY", "key-123", create=True), patch.object(
            mailnest_client._email_cfg, "MAIL_NEST_MAILBOX_TYPE", "bad-type", create=True
        ):
            with self.assertRaisesRegex(mailnest_client.MailNestClientError, "邮箱类型非法"):
                mailnest_client.pick_account()

    @patch("core.mailnest_client.time.sleep")
    @patch("core.mailnest_client.requests.request")
    def test_fetch_latest_otp_reads_code_match(self, request, sleep):
        response = Mock(status_code=200)
        response.json.return_value = {
            "code": "00000",
            "data": [{"code_match": "654321", "subject": "OpenAI code", "from": "noreply@openai.com", "timestamp": 205}],
        }
        request.return_value = response

        with patch.object(mailnest_client._email_cfg, "MAIL_NEST_API_KEY", "key-123", create=True):
            code = mailnest_client.fetch_latest_otp(
                "fresh@mailnest.test",
                after_ts=200,
                max_wait=1,
                poll_interval=1,
                settle_seconds=0,
            )

        self.assertEqual(code, "654321")


if __name__ == "__main__":
    unittest.main()
