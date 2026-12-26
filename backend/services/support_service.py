

def support_answer(question: str) -> dict:
	normalized = question.lower()
	if "cancel" in normalized:
		answer = "You can cancel an order while it is placed or accepted from its order details."
	elif "track" in normalized or "where" in normalized:
		answer = "Open the order tracking endpoint to view the current order status and rider location."
	elif "payment" in normalized or "refund" in normalized:
		answer = "Payment updates are shown with the order; refunds depend on the payment provider."
	else:
		answer = (
			"Please share your order ID and a brief description so support can help."
		)
	return {"answer": answer}