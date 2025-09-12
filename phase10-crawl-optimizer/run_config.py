"""
Crawler run configuration helpers.
"""

from typing import Dict


def get_fast_params(base_params: Dict) -> Dict:
    """Return non-JS params for fast attempts."""
    fast_params = base_params.copy()
    fast_params.pop('js_code', None)
    fast_params.pop('wait_for', None)
    fast_params.pop('remove_overlay_elements', None)
    return fast_params


def get_js_params(base_params: Dict, url: str) -> Dict:
    """Derive JS-enabled params by site type."""
    js_params = base_params.copy()

    if "hackernoon.com" in url:
        js_params['js_code'] = [
            "window.scrollTo(0, document.body.scrollHeight * 0.5);",
            "await new Promise(resolve => setTimeout(resolve, 3000));"
        ]
        js_params['wait_for'] = 'js:() => document.querySelectorAll("p").length > 5'

    elif "medium.com" in url:
        js_params['js_code'] = [
            "window.scrollTo(0, document.body.scrollHeight * 0.3);",
            "await new Promise(resolve => setTimeout(resolve, 1500));"
        ]
        js_params['wait_for'] = 'js:() => document.querySelector("article") !== null'

    else:
        js_params['js_code'] = [
            "window.scrollTo(0, document.body.scrollHeight * 0.4);",
            "await new Promise(resolve => setTimeout(resolve, 2000));"
        ]
        js_params['wait_for'] = 'js:() => document.querySelectorAll("p").length > 3'

    return js_params

