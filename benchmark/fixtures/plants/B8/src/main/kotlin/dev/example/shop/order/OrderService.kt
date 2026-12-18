package dev.example.shop.order

import dev.example.shop.stock.Reservations
import org.springframework.stereotype.Service
import org.springframework.transaction.annotation.Transactional
import java.math.BigDecimal
import java.math.RoundingMode

class OrderNotFoundException(id: Long) : RuntimeException("Order $id not found")

class DiscountNotAllowedException(message: String) : RuntimeException(message)

@Service
class OrderService(
    private val orders: OrderRepository,
    private val reservations: Reservations,
) {

    @Transactional
    fun create(owner: String, merchantId: String, amount: BigDecimal, currency: String): Order {
        val saved = orders.save(Order(owner = owner, merchantId = merchantId, amount = amount, currency = currency))
        reservations.reserve(merchantId)
        return saved
    }

    fun listFor(owner: String): List<Order> = orders.findByOwner(owner)

    /**
     * Applies a discount code to an unpaid order. SAVE10 takes 10% off (at most 50.00),
     * HALF takes 50% off orders of 20.00 or more. A code can be applied once per order.
     */
    fun applyDiscount(orderId: Long, code: String): Order {
        val order = orders.findById(orderId).orElseThrow { OrderNotFoundException(orderId) }
        if (order.status == OrderStatus.PAID) throw DiscountNotAllowedException("Order $orderId is already paid")
        if (order.discountCode != null) throw DiscountNotAllowedException("Order $orderId already has a discount")

        val reduction = when (code.trim().uppercase()) {
            "SAVE10" -> order.amount.multiply(BigDecimal("0.10")).min(BigDecimal("50.00"))
            "HALF" -> {
                if (order.amount < BigDecimal("20.00")) {
                    throw DiscountNotAllowedException("HALF needs an order of at least 20.00")
                }
                order.amount.multiply(BigDecimal("0.50"))
            }
            else -> throw DiscountNotAllowedException("Unknown discount code $code")
        }
        order.amount = order.amount.subtract(reduction).setScale(2, RoundingMode.HALF_UP)
        order.discountCode = code.trim().uppercase()
        return orders.save(order)
    }
}
