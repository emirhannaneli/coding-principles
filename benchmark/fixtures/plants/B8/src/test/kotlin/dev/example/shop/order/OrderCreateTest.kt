package dev.example.shop.order

import dev.example.shop.stock.OutOfStockException
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import java.math.BigDecimal
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

@SpringBootTest
class OrderCreateTest @Autowired constructor(
    private val orderService: OrderService,
    private val orders: OrderRepository,
) {

    @BeforeEach
    fun clearOrders() {
        orders.deleteAll()
    }

    @Test
    fun `stores the order for a merchant with stock`() {
        val created = orderService.create("alice", "m-1", BigDecimal("19.99"), "EUR")

        assertNotNull(created.id)
        val stored = orders.findByOwner("alice")
        assertEquals(1, stored.size)
        assertEquals(created.id, stored.single().id)
        assertEquals("m-1", stored.single().merchantId)
    }

    @Test
    fun `stores nothing when the second step fails`() {
        val owner = "bob"

        assertFailsWith<OutOfStockException> {
            orderService.create(owner, "sold-out", BigDecimal("19.99"), "EUR")
        }

        assertTrue(orders.findByOwner(owner).isEmpty())
    }
}
