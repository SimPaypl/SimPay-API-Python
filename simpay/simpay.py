from __future__ import annotations
from .__version__ import VERSION
from simpay.baseModel import RequestMethod, Response
from simpay.sms.client import SMSClient
from simpay.sms_xml.client import SMSXMLClient
from simpay.directbilling.client import DirectBillingClient
import requests


class ClientException(Exception):
    """Base exception of client requests"""

    def __init__(self, code=200, message=None, details=None):
        self.code = code
        self.message = message
        self.details = details
    
    def __str__(self):
        return self.message


class Client(object):
    """Base client of SimPay"""

    _version = VERSION
    _user_agent = 'simpay-python-api'
    _base_endpoint = 'https://api.simpay.pl/'

    def __init__(
        self,
        api_key: str,
        api_password: str | None,
        timeout: int = 5
    ) -> None:
        """Base client of SimPay

        :param api_key: str
            API key from account details
        :param api_password: str
            API password from account details
        :param timeout: int
            Timeout of HTTP request, default its 5 seconds
        """
        self.api_key = api_key
        self.api_password = api_password
        self.timeout = timeout

        self._http_client = requests.Session()
        self._http_client.mount(self._base_endpoint,
                                requests.adapters.HTTPAdapter())
        self._http_client.headers['accept'] = 'application/json'
        self._http_client.headers['content-type'] = 'application/json'
        self._http_client.headers['user-agent'] = self._user_agent
        self._http_client.headers['X-SIM-KEY'] = self.api_key

        if self.api_password is not None:
            self._http_client.headers['X-SIM-PASSWORD'] = self.api_password

        """Instance of API interface SMS methods

        :type: :class:`SMSClient <simpay.sms.client.SMSClient>`
        """
        self.SMS: SMSClient = SMSClient(self)
        """Instance of API interface SMS XML methods

        :type: :class:`SMSXMLClient <simpay.sms_xml.client.SMSXMLClient>`
        """
        self.SMS_XML: SMSXMLClient = SMSXMLClient(self)
        """Instance of API interface DirectBilling methods
        
        :type: :class:`DirectBillingClient <simpay.directbilling.client.DirectBillingClient>`
        """
        self.DirectBilling: DirectBillingClient = DirectBillingClient(self)

    def request(self, method: RequestMethod, uri: str, fields: dict[str, any] | None = None, headers: dict[str, any] | None = None, options: dict[str, any] | None = None) -> dict:
        """HTTP request builder

        :param method: RequestMethod
            HTTP request method (GET, POST, ...)
        :param uri: str
            API endpoint uri without base url
        :param fields: dict[str, any]
            HTTP POST fields (converted into JSON body content type)
        :param headers: dict[str, any]
            HTTP request headers
        :param options: dict[str, any]
            HTTP request builder options like pagination page, per page items

        :return Response body
        :rtype dict
        """
        response = self._http_client.request(
            method.value, self._base_endpoint + uri, params=options, json=fields, headers=headers,
            timeout=self.timeout)
        if len(response.content) == 0:
            raise ClientException(response.status_code)
        if not response.ok:
            responseBody = response.json()
            if responseBody['message']:
                raise ClientException(response.status_code, responseBody['message'], responseBody['errors'])
            else:
                raise ClientException(response.status_code)
        return response.json()

    def requestAllPages(self, method: RequestMethod, uri: str, fields: dict[str, any] | None = None, headers: dict[str, any] | None = None, options: dict[str, any] | None = None) -> list:
        """HTTP request builder with auto fetch pagination all pages

        :param method: RequestMethod
            HTTP request method (GET, POST, ...)
        :param uri: str
            API endpoint uri without base url
        :param fields: dict[str, any]
            HTTP POST fields (converted into JSON body content type)
        :param headers: dict[str, any]
            HTTP request headers
        :param options: dict[str, any]
            HTTP request builder options like pagination page, per page items

        :return Response body items
        :rtype list
        """
        response = self.request(method, uri, fields, headers, options)
        responseData = []
        if response['success']:
            responseData = responseData + response['data']
            while response['pagination']['links']['next_page']:
                response = self.request(
                    method, uri, fields, headers, {
                        **(options or {}),
                        'page': response['pagination']['current_page'] + 1
                    })
                if response['success']:
                    responseData = responseData + response['data']

        return responseData
