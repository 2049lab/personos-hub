"""Check an account-scoped server cannot turn pagination into credential forwarding."""
from http import client
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared/instances'))
sys.path.insert(0, str(ROOT / 'shared/snapshots'))
import endpoint


class InstanceTest(unittest.TestCase):
    def test_endpoint(self):
        self.assertEqual(endpoint.parse("https://Books.EXAMPLE:443/base/#reader"),
                         ("books.example", "/base", "reader"))
        self.assertEqual(endpoint.parse("https://192.168.1.10:8443"), ("192.168.1.10:8443", "", ""))
        for address in ("http://example.org", "https://evil@real", "https://.org", "https://host:100000",
                        "https://127.1", "https://0x7f.0.0.1", "https://host/../x", "https://host//path",
                        "https://host?q", "https://host/one%2Ftwo", "https://host#me#you", "https://host\t"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                endpoint.parse(address)

    @patch.object(client, "HTTPSConnection")
    def test_credentials_never_follow_redirects(self, connection):
        read = endpoint.reader("host", "/prefix", "linkding", "example-key")
        request = connection.return_value
        response = request.getresponse.return_value
        response.status = 302
        with self.assertRaises(ValueError):
            read("/api/bookmarks/", {"q": "a b"})
        connection.assert_called_once_with("host", timeout=15)
        self.assertEqual(request.request.call_args.args, ("GET", "/prefix/api/bookmarks/?q=a+b"))
        self.assertEqual(request.request.call_args.kwargs["headers"]["Authorization"], "Token example-key")
        request.close.assert_called_once()
        for route in ("https://elsewhere", "//host/api/", "/api/../admin", "/api/x?next=1", "/browser"):
            with self.assertRaises(ValueError):
                read(route, {})
        self.assertEqual(connection.call_count, 1)

    def test_namespace(self):
        key = endpoint.digest("service", "one", "/prefix", "owner")
        for parts in (("service", "two", "/prefix", "owner"), ("service", "one", "", "owner"),
                      ("service", "one", "/prefix", "other")):
            self.assertNotEqual(key, endpoint.digest(*parts))
