import asyncio
from backend.mcp_server import TOOL_FUNCTIONS, execute_mcp_tool, mcp
from tests.conftest import register_user


def test_all_eight_mcp_tools_registered():
    expected = {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }
    assert set(TOOL_FUNCTIONS.keys()) == expected
    registered = asyncio.run(mcp.list_tools())
    registered_names = {tool.name for tool in registered}
    assert expected.issubset(registered_names)


def test_mcp_end_to_end_tool_flow(client, db_session):
    _, user_dict, _ = register_user(client, "mcp_flow@example.com", diet="nonveg", allergens=[])
    from backend.models import User

    user = db_session.query(User).filter(User.id == user_dict["id"]).first()
    res_search = execute_mcp_tool("search_restaurants", {"city": "Bengaluru", "only_open": True}, db_session, user)
    assert res_search["count"] > 0

    res_menu = execute_mcp_tool("get_menu", {"restaurant_id": "R001"}, db_session, user)
    assert res_menu["count"] > 0

    res_add = execute_mcp_tool("add_to_cart", {"dish_id": "D0001", "quantity": 1}, db_session, user)
    assert res_add["ok"] is True

    res_cart = execute_mcp_tool("view_cart", {}, db_session, user)
    assert res_cart["item_count"] == 1

    res_preview = execute_mcp_tool("preview_order", {}, db_session, user)
    assert res_preview["ok"] is True
    token = res_preview["confirmation_token"]

    res_place = execute_mcp_tool(
        "place_order",
        {"confirmation_token": token, "is_confirmed": True},
        db_session,
        user,
    )
    assert res_place["ok"] is True
    order_id = res_place["order"]["order_id"]

    res_track = execute_mcp_tool("track_order", {"order_id": order_id}, db_session, user)
    assert res_track["ok"] is True
    assert res_track["order"]["status"] == "Confirmed"

    res_cancel = execute_mcp_tool("cancel_order", {"order_id": order_id}, db_session, user)
    assert res_cancel["ok"] is True
    assert res_cancel["order"]["status"] == "Cancelled"


def test_mcp_http_endpoint_auth_and_tools(client):
    unauth = client.post(
        "/mcp/",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
    )
    assert unauth.status_code == 401

    _, _, token = register_user(client, "mcp_http@example.com", diet="veg", allergens=["peanut"])
    resp = client.post(
        "/mcp/",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        },
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
    )
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    tools = payload.get("result", {}).get("tools", [])
    names = {t["name"] for t in tools}
    assert "search_restaurants" in names
    assert "get_menu" in names
    assert "add_to_cart" in names
    assert "place_order" in names
    assert "cancel_order" in names
