"""HTTPS sessions for the two data providers."""

import ssl
import sys

import requests


class WindowsTrustAdapter(requests.adapters.HTTPAdapter):
    """Use Windows' trusted certificates unless an explicit CA bundle is provided."""

    def build_connection_pool_key_attributes(self, request, verify, cert=None):
        host, options = super().build_connection_pool_key_attributes(request, verify, cert)
        if verify is True:
            options["ssl_context"] = ssl.create_default_context()
        return host, options


def session_for(url):
    session = requests.Session()
    if sys.platform == "win32":
        session.mount(url, WindowsTrustAdapter())
    return session
