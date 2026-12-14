package dev.example.shop.payment

import dev.example.shop.order.Order
import dev.example.shop.order.OrderNotFoundException
import dev.example.shop.order.OrderRepository
import dev.example.shop.order.OrderStatus
import org.springframework.stereotype.Service
import java.math.BigDecimal
import java.math.RoundingMode

@Service
class PaymentService(
    private val orders: OrderRepository,
    private val acmePay: AcmePayClient,
) {

    /** Charges the order through AcmePay and marks it paid. */
    fun pay(orderId: Long): Order {
        val order = orders.findById(orderId).orElseThrow { OrderNotFoundException(orderId) }
        if (order.status == OrderStatus.PAID) throw PaymentFailedException("Order $orderId is already paid")

        val amountMinor = toMinorUnits(order.amount)
        val reference = try {
            acmePay.charge(amountMinor, order.currency, "order-$orderId")
        } catch (failure: Exception) {
            throw PaymentFailedException("Payment failed")
        }
        order.status = OrderStatus.PAID
        order.paymentReference = reference
        return orders.save(order)
    }

    /** Rounds to whole cents, half up, then expresses the amount in cents. */
    internal fun toMinorUnits(amount: BigDecimal): Long =
        amount.setScale(2, RoundingMode.HALF_UP).movePointRight(2).longValueExact()
}
