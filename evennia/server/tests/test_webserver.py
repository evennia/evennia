"""
Tests for the webserver X-Forwarded-For handling.

"""

import os
from unittest import mock

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "evennia.settings_default")

import django

django.setup()

from django.test import SimpleTestCase
from twisted.web import http

from evennia.server import webserver


class TestXForwardedFor(SimpleTestCase):
    """
    Test HTTPChannelWithXForwardedFor with IPv4 and IPv6 transports.

    """

    def _run(self, client, header=None):
        channel = mock.Mock()
        channel.requests = [mock.Mock(getHeader=lambda name: header)]
        channel.transport.client = client
        with mock.patch.object(http.HTTPChannel, "allHeadersReceived", lambda self: None):
            webserver.HTTPChannelWithXForwardedFor.allHeadersReceived(channel)
        return channel.transport.client

    def test_ipv4(self):
        self.assertEqual(self._run(("1.2.3.4", 5000)), ("1.2.3.4", 5000))

    def test_ipv6_tuple_does_not_crash(self):
        client = ("2001:db8::1", 50000, 0, 0)
        self.assertEqual(self._run(client), client)

    def test_ipv6_forwarded_keeps_tuple_shape(self):
        with mock.patch.object(webserver, "_UPSTREAM_IPS", ["2001:db8::1"]):
            result = self._run(("2001:db8::1", 50000, 0, 0), "9.9.9.9, 8.8.8.8")
        self.assertEqual(result, ("9.9.9.9", 50000, 0, 0))

    def test_ipv4_mapped_matches_upstream(self):
        with mock.patch.object(webserver, "_UPSTREAM_IPS", ["127.0.0.1"]):
            result = self._run(("::ffff:127.0.0.1", 50000, 0, 0), "9.9.9.9")
        self.assertEqual(result, ("9.9.9.9", 50000, 0, 0))
