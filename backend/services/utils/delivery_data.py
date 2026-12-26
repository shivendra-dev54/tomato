from models.delivery import Delivery

def delivery_data(delivery: Delivery) -> dict:
	return {
		"id": delivery.id,
		"order_id": delivery.order_id,
		"rider_id": delivery.rider_id,
		"status": delivery.status.value,
		"assigned_at": delivery.assigned_at,
		"picked_up_at": delivery.picked_up_at,
		"delivered_at": delivery.delivered_at,
	}