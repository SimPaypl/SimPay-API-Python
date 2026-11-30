from typing import TYPE_CHECKING
from xml.sax.saxutils import escape
import hashlib
import hmac
import secrets
import string
from simpay.sms_xml.models import PARAMS

if TYPE_CHECKING:
    from simpay import Client

# Letters and digits without the easily confused O and 0.
CODE_ALPHABET = string.ascii_uppercase.replace('O', '') + string.digits.replace('0', '')


class SMSXMLClient:
    def __init__(self, client: 'Client') -> None:
        self._client = client

    def check_parameters(self, request, service_key: str) -> bool:
        """Checks an SMS XML request sent by SimPay.

        :param request: posted form fields
        :param service_key: the key of the SMS service (not the account API key)
        """
        for param in PARAMS:
            if request.get(param) is None:
                return False

        return hmac.compare_digest(str(request.get("sign")), self.sign(request, service_key))

    @staticmethod
    def generate_code(length: int = 6) -> str:
        """Returns a random code. Uses secrets, so codes cannot be predicted."""
        return ''.join(secrets.choice(CODE_ALPHABET) for _ in range(length))

    @staticmethod
    def generate_xml(text: str) -> str:
        """Returns the response SimPay expects: the reply SMS text inside <sms-text>.

        SimPay accepts up to 160 letters, digits, spaces and - . : , ( ) + ! /.
        """
        return ("<?xml version=\"1.0\" encoding=\"UTF-8\"?><sms-response><sms-text>"
                + escape(text)
                + "</sms-text></sms-response>")

    @staticmethod
    def sign(request, service_key: str) -> str:
        return hashlib.sha256(
            (
                str(request.get("sms_id")) +
                str(request.get("sms_text")) +
                str(request.get("sms_from")) +
                str(request.get("send_number")) +
                str(request.get("send_time")) +
                str(service_key)
            ).encode("utf8")
        ).hexdigest()
