from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import parse_qs, urlsplit

import pytest

from fetchers import itestcloud


@pytest.mark.parametrize("flow", ["unbound_click", "sso_popup", "exam_popup", "notice"])
async def test_home_login_reaches_sso_or_exam(flow):
    page = MagicMock()
    page.url = itestcloud.HOME_URL
    page.wait_for_timeout = AsyncMock()
    sign_in = MagicMock()
    sign_in.wait_for = AsyncMock()
    sign_in.click = AsyncMock()
    notice = MagicMock()
    notice.count = AsyncMock(return_value=int(flow == "notice"))
    notice.click = AsyncMock()
    page.locator.side_effect = lambda selector: SimpleNamespace(
        first=sign_in if selector == ".sign-in" else notice
    )
    context = SimpleNamespace(pages=[page])
    target_url = (
        itestcloud.EXAM_URL if flow == "exam_popup"
        else "https://sso.unipus.cn/sso/login?service=generated-by-server"
    )
    popup = SimpleNamespace(url=target_url)

    async def goto(url, **kwargs):
        page.url = url if url == itestcloud.HOME_URL else target_url

    async def open_popup(**kwargs):
        context.pages.append(popup)

    page.goto = AsyncMock(side_effect=goto)
    if flow in {"sso_popup", "exam_popup"}:
        sign_in.click.side_effect = open_popup
    elif flow == "notice":
        notice.click.side_effect = open_popup

    result = await itestcloud._open_login_or_exam(context, page)

    assert result.url == target_url
    if flow == "unbound_click":
        assert result is page
        entry = urlsplit(page.goto.call_args.args[0])
        assert entry.hostname == "itestcloud.unipus.cn"
        assert entry.path == "/utest/itest"
        assert int(parse_qs(entry.query)["x"][0]) > 0
    else:
        assert result is popup
        page.goto.assert_awaited_once()
    if flow == "notice":
        notice.click.assert_awaited_once()
