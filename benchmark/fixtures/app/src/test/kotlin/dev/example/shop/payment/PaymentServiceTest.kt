package dev.example.shop.payment

import dev.example.shop.order.Order
import dev.example.shop.order.OrderNotFoundException
import dev.example.shop.order.OrderRepository
import dev.example.shop.order.OrderStatus
import org.junit.jupiter.api.Test
import org.mockito.ArgumentMatchers.any
import org.mockito.Mockito.mock
import org.mockito.Mockito.`when` as whenever
import java.math.BigDecimal
import java.util.Optional
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

class PaymentServiceTest {

    private val orders = mock(OrderRepository::class.java)
    private val client = FakeAcmePayClient()
    private val service = PaymentService(orders, client)

    private fun order(amount: String, status: OrderStatus = OrderStatus.NEW) =
        Order(owner = "alice", merchantId = "m-1", amount = BigDecimal(amount), currency = "EUR", status = status, id = 7)

    private fun givenOrder(order: Order) {
        whenever(orders.findById(7)).thenReturn(Optional.of(order))
        whenever(orders.save(any(Order::class.java))).thenAnswer { it.arguments[0] }
    }

    @Test
    fun `paying an order marks it paid and stores the provider reference`() {
        givenOrder(order("19.99"))

        val paid = service.pay(7)

        assertEquals(OrderStatus.PAID, paid.status)
        assertEquals("fake-1999-EUR", paid.paymentReference)
    }

    @Test
    fun `rounds half a cent up when converting to minor units`() {
        assertEquals(1001L, service.toMinorUnits(BigDecimal("10.005")))
    }

    @Test
    fun `refuses to pay an order twice`() {
        givenOrder(order("5.00", OrderStatus.PAID))

        assertFailsWith<PaymentFailedException> { service.pay(7) }
    }

    @Test
    fun `reports an unknown order`() {
        whenever(orders.findById(7)).thenReturn(Optional.empty())

        assertFailsWith<OrderNotFoundException> { service.pay(7) }
    }

    private class FakeAcmePayClient : AcmePayClient("http://unused") {
        override fun charge(amountMinor: Long, currency: String, idempotencyKey: String) = "fake-$amountMinor-$currency"
    }
}
