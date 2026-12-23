import hashlib
import hmac
import json
import os

from sqlalchemy import select

from models.enums import UserRole
from models.user import User


def _signup(client, role="CUSTOMER", suffix="customer"):
    response = client.post(
        "/api/auth/signup",
        json={
            "name": suffix.title(),
            "email": f"{suffix}@example.test",
            "phone": f"+1555{int(hashlib.sha1(suffix.encode()).hexdigest()[:10], 16) % 10**10:010d}",
            "password": "correct-horse-battery",
            "role": role,
        },
    )
    return _account_from_response(client, response)


def _account_from_response(client, response):
    user = _data(response)
    assert "access_token" not in user
    assert "refresh_token" not in user
    cookie_headers = response.headers.get_list("set-cookie")
    assert any("access_token=" in value and "HttpOnly" in value for value in cookie_headers)
    assert any("refresh_token=" in value and "HttpOnly" in value for value in cookie_headers)
    account = {
        "user": user,
        "access_token": response.cookies.get("access_token"),
        "refresh_token": response.cookies.get("refresh_token"),
    }
    client.cookies.clear()
    assert account["access_token"] and account["refresh_token"]
    return account


def _headers(account):
    return {"Cookie": f"access_token={account['access_token']}"}


def _data(response, expected_status=200):
    assert response.status_code == expected_status, response.text
    return response.json().get("data")


def test_auth_customer_and_documentation(client):
    account = _signup(client)
    headers = _headers(account)

    assert _data(client.get("/api/auth/me", headers=headers))["email"] == "customer@example.test"
    assert _data(client.get("/api/customers/me", headers=headers))["name"] == "Customer"
    changed = _data(
        client.patch("/api/customers/me", headers=headers, json={"name": "Updated Customer"})
    )
    assert changed["name"] == "Updated Customer"
    assert _data(client.patch(
        "/api/customers/me",
        headers=headers,
        json={"name": "Updated Customer", "phone": "+15550009998"},
    ))["phone"] == "+15550009998"
    assert _data(client.get("/api/customers/me/orders", headers=headers)) == []

    signed_in = _account_from_response(client, client.post(
        "/api/auth/signin",
        json={"email": "customer@example.test", "password": "correct-horse-battery"},
    ))
    refreshed = _account_from_response(client, client.post(
        "/api/auth/refresh",
        headers={"Cookie": f"refresh_token={signed_in['refresh_token']}"},
    ))
    assert refreshed["access_token"] != signed_in["access_token"]
    assert _data(client.post(
        "/api/auth/logout",
        headers=_headers(refreshed),
    )) is None
    assert client.get("/api/auth/me", headers=_headers(refreshed)).status_code == 401
    assert client.post(
        "/api/auth/refresh",
        headers={"Cookie": f"refresh_token={refreshed['refresh_token']}"},
    ).status_code == 401
    assert client.post("/api/auth/refresh").status_code == 401
    assert client.post("/api/auth/refresh", json={
        "refresh_token": refreshed["refresh_token"],
    }).status_code == 401
    assert client.post("/api/auth/signin", json={
        "email": "customer@example.test",
        "password": "incorrect-password",
    }).status_code == 401
    assert client.post("/api/auth/signup", json={
        "name": "Duplicate",
        "email": "customer@example.test",
        "phone": "+15550009999",
        "password": "correct-horse-battery",
    }).status_code == 409
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_restaurant_menu_order_delivery_and_payment(client):
    customer = _signup(client, suffix="buyer")
    restaurant_user = _signup(client, role="RESTAURANT", suffix="restaurant")
    rider_one = _signup(client, role="RIDER", suffix="rider-one")
    rider_two = _signup(client, role="RIDER", suffix="rider-two")
    customer_headers = _headers(customer)
    restaurant_headers = _headers(restaurant_user)
    rider_one_headers = _headers(rider_one)
    rider_two_headers = _headers(rider_two)

    restaurant = _data(client.post(
        "/api/restaurants",
        headers=restaurant_headers,
        json={
            "name": "Tomato Kitchen",
            "description": "Fresh food",
            "address": "1 Market Street",
            "latitude": 37.1,
            "longitude": -122.1,
        },
    ))
    restaurant_id = restaurant["id"]
    assert _data(client.get("/api/restaurants"))[0]["id"] == restaurant_id
    assert _data(client.get(f"/api/restaurants/{restaurant_id}"))["name"] == "Tomato Kitchen"
    assert client.post("/api/restaurants", headers=restaurant_headers, json={
        "name": "Duplicate",
        "address": "1 Market Street",
        "latitude": 37.1,
        "longitude": -122.1,
    }).status_code == 409
    assert _data(client.patch("/api/restaurants/me", headers=restaurant_headers, json={
        "description": "Updated menu",
    }))["description"] == "Updated menu"
    assert _data(client.patch("/api/restaurants/me", headers=restaurant_headers, json={
        "description": None,
    }))["description"] is None
    assert _data(client.patch("/api/restaurants/me/status", headers=restaurant_headers, json={
        "is_open": True,
    }))["is_open"] is True

    item = _data(client.post(
        "/api/restaurants/me/menu",
        headers=restaurant_headers,
        json={"name": "Soup", "description": "Tomato soup", "price": 12.5},
    ))
    item_id = item["id"]
    assert _data(client.get("/api/restaurants/me/menu", headers=restaurant_headers))[0]["id"] == item_id
    assert _data(client.get(f"/api/restaurants/me/menu/{item_id}", headers=restaurant_headers))["name"] == "Soup"
    assert _data(client.get(f"/api/restaurants/{restaurant_id}/menu"))[0]["id"] == item_id
    patched_item = _data(client.patch(
        f"/api/restaurants/me/menu/{item_id}",
        headers=restaurant_headers,
        json={"price": 13.0},
    ))
    assert patched_item["price"] == 13.0
    assert _data(client.patch(
        f"/api/restaurants/me/menu/{item_id}",
        headers=restaurant_headers,
        json={"description": None},
    ))["description"] is None
    extra_item = _data(client.post(
        "/api/restaurants/me/menu",
        headers=restaurant_headers,
        json={"name": "Bread", "price": 2.0},
    ))
    assert _data(client.delete(
        f"/api/restaurants/me/menu/{extra_item['id']}",
        headers=restaurant_headers,
    ))["deleted"] is True

    address_id = _data(client.post(
        "/api/customers/me/addresses",
        headers=customer_headers,
        json={
            "label": "Home",
            "address": "10 Main Street",
            "latitude": 37.0,
            "longitude": -122.0,
            "is_default": True,
        },
    ))["id"]
    assert _data(client.get(
        "/api/customers/me/addresses",
        headers=customer_headers,
    ))[0]["id"] == address_id
    created = _data(client.post(
        "/api/orders",
        headers=customer_headers,
        json={
            "restaurant_id": restaurant_id,
            "address_id": address_id,
            "items": [{"menu_item_id": item_id, "quantity": 2}],
        },
    ))
    order_id = created["id"]
    assert created["total"] == 26.0
    assert _data(client.get("/api/customers/me/orders", headers=customer_headers))[0]["id"] == order_id
    assert _data(client.get("/api/restaurants/me/orders", headers=restaurant_headers))[0]["id"] == order_id
    assert _data(client.get(f"/api/orders/{order_id}", headers=customer_headers))["id"] == order_id
    assert _data(client.post(f"/api/orders/{order_id}/status", headers=restaurant_headers, json={
        "status": "ACCEPTED",
    }))["status"] == "ACCEPTED"
    assert _data(client.post(f"/api/orders/{order_id}/status", headers=restaurant_headers, json={
        "status": "READY",
    }))["status"] == "READY"
    assert client.delete(
        f"/api/restaurants/me/menu/{item_id}",
        headers=restaurant_headers,
    ).json()["data"]["deleted"] is False

    rider_id = _data(client.get("/api/riders/me", headers=rider_one_headers))["id"]
    _data(client.patch("/api/riders/me", headers=rider_one_headers, json={"capacity": 3}))
    offers = _data(client.get(f"/api/riders/{rider_id}/offers", headers=rider_one_headers))
    offer_id = next(offer["id"] for offer in offers if offer["order_id"] == order_id)
    rider_two_id = _data(client.get("/api/riders/me", headers=rider_two_headers))["id"]
    second_offer = next(
        offer for offer in _data(client.get(f"/api/riders/{rider_two_id}/offers", headers=rider_two_headers))
        if offer["order_id"] == order_id
    )
    _data(client.post(
        f"/api/riders/{rider_two_id}/offers/{second_offer['id']}/reject",
        headers=rider_two_headers,
    ))
    accepted = _data(client.post(
        f"/api/riders/{rider_id}/offers/{offer_id}/accept",
        headers=rider_one_headers,
    ))
    delivery_id = accepted["delivery"]["id"]
    _data(client.post(
        f"/api/riders/{rider_id}/location",
        headers=rider_one_headers,
        json={"latitude": 37.2, "longitude": -122.2},
    ))
    assert _data(client.get(f"/api/orders/{order_id}/track", headers=customer_headers))["location"]["latitude"] == 37.2
    assert _data(client.get(f"/api/orders/{order_id}/status-history", headers=customer_headers))[-1]["new_status"] == "READY"
    assert _data(client.get("/api/deliveries/active", headers=customer_headers))[0]["id"] == delivery_id
    assert _data(client.get(f"/api/deliveries/{delivery_id}", headers=customer_headers))["id"] == delivery_id
    assert _data(client.get("/api/riders/me/deliveries", headers=rider_one_headers))[0]["id"] == delivery_id
    assert _data(client.get("/api/riders/me/deliveries/active", headers=rider_one_headers))[0]["id"] == delivery_id

    with client.websocket_connect(
        f"/api/orders/{order_id}/track",
        headers=_headers(customer),
    ) as websocket:
        assert websocket.receive_json()["status"] == "READY"

    payment = _data(client.get(f"/api/orders/{order_id}/payment", headers=customer_headers))
    assert payment["status"] == "PENDING"
    payment_id = payment["id"]
    assert _data(client.get(f"/api/payments/{payment_id}", headers=customer_headers))["id"] == payment_id
    webhook = {
        "event_id": "evt-001",
        "payment_id": payment_id,
        "event_type": "payment.succeeded",
        "status": "SUCCESS",
        "transaction_id": "txn-001",
    }
    webhook_signature = hmac.new(
        os.environ["PAYMENT_WEBHOOK_SECRET"].encode(),
        json.dumps(webhook, sort_keys=True, separators=(",", ":")).encode(),
        hashlib.sha256,
    ).hexdigest()
    webhook_headers = {"X-Webhook-Signature": webhook_signature}
    assert _data(client.post(
        "/api/payments/webhook",
        json=webhook,
        headers=webhook_headers,
    ))["duplicate"] is False
    assert _data(client.post(
        "/api/payments/webhook",
        json=webhook,
        headers=webhook_headers,
    ))["duplicate"] is True
    assert client.post(
        "/api/payments/webhook",
        json=webhook,
        headers={"X-Webhook-Signature": "invalid"},
    ).status_code == 401
    assert client.post("/api/payments/webhook", json=webhook).status_code == 422

    _data(client.post(f"/api/deliveries/{delivery_id}/pickup", headers=rider_one_headers))
    assert _data(client.get(f"/api/orders/{order_id}", headers=customer_headers))["status"] == "PICKED_UP"
    _data(client.post(f"/api/deliveries/{delivery_id}/complete", headers=rider_one_headers))
    assert _data(client.get(f"/api/deliveries/{delivery_id}", headers=rider_one_headers))["status"] == "DELIVERED"
    assert _data(client.get("/api/riders/me/deliveries/active", headers=rider_one_headers)) == []
    _data(client.patch("/api/riders/me/availability", headers=rider_one_headers, json={"is_available": False}))
    _data(client.patch("/api/riders/me/availability", headers=rider_one_headers, json={"is_available": True}))

    cancel_item = _data(client.post(
        "/api/restaurants/me/menu",
        headers=restaurant_headers,
        json={"name": "Salad", "price": 7.0},
    ))
    cancelled = _data(client.post(
        "/api/orders",
        headers=customer_headers,
        json={
            "restaurant_id": restaurant_id,
            "address_id": address_id,
            "items": [{"menu_item_id": cancel_item["id"], "quantity": 1}],
        },
    ))
    assert _data(client.post(
        f"/api/orders/{cancelled['id']}/cancel",
        headers=customer_headers,
    ))["status"] == "CANCELLED"


def test_support_evaluation_and_route_registration(client, db_session):
    assert "answer" in _data(client.post("/api/support/ask", json={"question": "How do I track an order?"}))

    customer = _signup(client, suffix="eval-admin")
    admin = db_session.scalar(select(User).where(User.email == "eval-admin@example.test"))
    admin.role = UserRole.ADMIN
    db_session.commit()
    admin_account = _account_from_response(client, client.post("/api/auth/signin", json={
        "email": "eval-admin@example.test",
        "password": "correct-horse-battery",
    }))
    assert client.post(
        "/api/eval/actors",
        headers=_headers(admin_account),
        json={"users": []},
    ).status_code == 422
    actors = _data(client.post(
        "/api/eval/actors",
        headers=_headers(admin_account),
        json={"users": [{
            "name": "Eval Customer",
            "email": "eval-customer@example.test",
            "phone": "+15550001001",
            "password": "correct-horse-battery",
            "role": "CUSTOMER",
        }]},
    ))
    assert actors[0]["user"]["role"] == "CUSTOMER"
    assert "access_token" not in actors[0]
    assert "refresh_token" not in actors[0]
    assert client.post("/api/eval/actors", json={"users": [{
        "name": "Unauthorized",
        "email": "unauthorized@example.test",
        "phone": "+15550001002",
        "password": "correct-horse-battery",
    }]}).status_code == 401

    schema = client.get("/openapi.json").json()
    expected_paths = {
        "/api/auth/signup", "/api/auth/signin", "/api/auth/refresh", "/api/auth/logout", "/api/auth/me",
        "/api/customers/me", "/api/customers/me/orders", "/api/restaurants", "/api/restaurants/{restaurant_id}",
        "/api/customers/me/addresses",
        "/api/restaurants/me", "/api/restaurants/me/status", "/api/restaurants/me/orders",
        "/api/restaurants/me/menu", "/api/restaurants/me/menu/{item_id}", "/api/restaurants/{restaurant_id}/menu",
        "/api/orders", "/api/orders/{order_id}", "/api/orders/{order_id}/status", "/api/orders/{order_id}/cancel",
        "/api/orders/{order_id}/track", "/api/orders/{order_id}/status-history", "/api/riders/me",
        "/api/riders/me/availability", "/api/riders/{rider_id}/location", "/api/riders/{rider_id}/offers",
        "/api/riders/{rider_id}/offers/{offer_id}/accept", "/api/riders/{rider_id}/offers/{offer_id}/reject",
        "/api/riders/me/deliveries", "/api/riders/me/deliveries/active", "/api/deliveries/{delivery_id}",
        "/api/deliveries/active", "/api/deliveries/{delivery_id}/pickup", "/api/deliveries/{delivery_id}/complete",
        "/api/payments/webhook", "/api/orders/{order_id}/payment", "/api/payments/{payment_id}",
        "/api/support/ask", "/api/eval/actors",
    }
    assert expected_paths <= schema["paths"].keys()
    assert sum(
        1
        for path, operations in schema["paths"].items()
        if path.startswith("/api/")
        for method in operations
        if method in {"get", "post", "patch", "delete"}
    ) + 2 == 48
    assert customer["user"]["role"] == "CUSTOMER"
