import asyncio
import socket
import threading
import time

import httpx2
import pytest
import uvicorn
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from twiggy_genie_mcp.backend.main import app

TOOLS={
    "search_restaurants","get_menu","add_to_cart","view_cart",
    "preview_order","place_order","track_order","cancel_order",
}


@pytest.fixture(scope="module")
def url(database):
    """Runs the real app on a free port, so we test it like an outside client."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]

    server=uvicorn.Server(uvicorn.Config(app,port=port,log_level="warning"))
    thread=threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        assert thread.is_alive(),"server failed to start"
        time.sleep(0.05)

    yield f"http://127.0.0.1:{port}"
    server.should_exit=True
    thread.join()


def use_mcp(url,steps,**profile):
    """Gets an eval token and runs steps(call,client) as that user."""
    body={"diet":"nonveg","allergens":[],"city":"Bengaluru","budget":500}|profile
    token=httpx2.post(f"{url}/api/eval/token",json=body).json()["token"]

    async def run():
        headers={"Authorization":f"Bearer {token}"}
        async with httpx2.AsyncClient(headers=headers,timeout=30) as http:
            async with Client(streamable_http_client(f"{url}/mcp",http_client=http)) as client:
                async def call(tool,**arguments):
                    result=await client.call_tool(tool,arguments)
                    if result.is_error:
                        return result.content[0].text
                    return result.structured_content

                return await steps(call,client)

    return asyncio.run(run())


def test_no_token_or_bad_token_is_401_without_redirect(url):
    body={"jsonrpc":"2.0","id":1,"method":"tools/list"}
    for headers in ({},{"Authorization":"Bearer nope"}):
        assert httpx2.post(f"{url}/mcp",json=body,headers=headers).status_code==401


def test_exact_tools_with_schemas(url):
    async def steps(call,client):
        return (await client.list_tools()).tools

    tools=use_mcp(url,steps)
    assert {tool.name for tool in tools}==TOOLS
    assert all(tool.input_schema and tool.output_schema for tool in tools)


def test_full_order(url):
    async def steps(call,client):
        found=await call("search_restaurants",min_spice=3,max_price=300,max_eta_minutes=30)
        dishes=[d for r in found["restaurants"] for d in r["matching_dishes"]]
        assert dishes
        assert all(
            d["price"]<=300 and d["spice_level"]>=3 and d["eta_minutes"]<=30
            and d["veg_type"]=="veg" and "peanut" not in d["allergens"]
            for d in dishes
        )

        dish=dishes[0]["id"]
        await call("add_to_cart",dish_id=dish)
        cart=await call("add_to_cart",dish_id=dish,quantity=2,mode="set")
        assert [item["quantity"] for item in cart["items"]]==[2]

        assert "CONFIRMATION_INVALID" in await call("place_order",confirmation_id="made-up")

        preview=await call("preview_order")
        order=await call("place_order",confirmation_id=preview["confirmation_id"])
        assert order["status"]=="PLACED" and order["total"]==dishes[0]["price"]*2
        assert "CONFIRMATION_USED" in await call("place_order",confirmation_id=preview["confirmation_id"])

        assert (await call("track_order"))["id"]==order["id"]
        assert (await call("cancel_order",order_id=order["id"]))["status"]=="CANCELLED"

    use_mcp(url,steps,diet="veg",allergens=["peanuts"])


def test_query_matches_any_part_of_a_dish_name(url):
    async def steps(call,client):
        name=(await call("get_menu",restaurant_id="R001"))["dishes"][0]["name"]
        found=await call("search_restaurants",query=name[1:-1],limit=20)
        assert any(d["name"]==name for r in found["restaurants"] for d in r["matching_dishes"])

    use_mcp(url,steps)


def test_swap_and_remove(url):
    async def steps(call,client):
        await call("add_to_cart",dish_id="D0001")
        await call("add_to_cart",dish_id="D0001",mode="remove")
        cart=await call("add_to_cart",dish_id="D0005")
        assert [item["dish_id"] for item in cart["items"]]==["D0005"]

    use_mcp(url,steps)


def test_guardrails_apply_to_direct_tool_calls(url):
    async def steps(call,client):
        assert "ALLERGEN_CONFLICT" in await call("add_to_cart",dish_id="D0003")
        assert "DIET_CONFLICT" in await call("add_to_cart",dish_id="D0002")
        assert "NOT_FOUND" in await call("track_order")

        await call("add_to_cart",dish_id="D0001",quantity=6)
        preview=await call("preview_order")
        assert preview["requires_high_value_ack"] and preview["over_budget"]
        assert "HIGH_VALUE_ACK_REQUIRED" in await call(
            "place_order",confirmation_id=preview["confirmation_id"]
        )

    use_mcp(url,steps,diet="veg",allergens=["tree nuts"])


def test_users_do_not_see_each_other(url):
    async def order(call,client):
        await call("add_to_cart",dish_id="D0001")
        preview=await call("preview_order")
        return await call("place_order",confirmation_id=preview["confirmation_id"])

    placed=use_mcp(url,order)

    async def snoop(call,client):
        assert "CART_EMPTY" in await call("view_cart")
        assert "NOT_FOUND" in await call("track_order",order_id=placed["id"])
        assert "NOT_FOUND" in await call("cancel_order",order_id=placed["id"])

    use_mcp(url,snoop)
