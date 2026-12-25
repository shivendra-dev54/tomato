from models.order import Order

def order_data(order: Order) -> dict:
	return {
		"id": order.id,
		"customer_id": order.customer_id,
		"restaurant_id": order.restaurant_id,
		"address_id": order.address_id,
		"status": order.status.value,
		"total": float(order.total),
		"created_at": order.created_at,
		"items": [
			{
				"id": item.id,
				"menu_item_id": item.menu_item_id,
				"name": item.menu_item.name,
				"quantity": item.quantity,
				"unit_price": float(item.unit_price),
			}
			for item in order.items
		],
	}