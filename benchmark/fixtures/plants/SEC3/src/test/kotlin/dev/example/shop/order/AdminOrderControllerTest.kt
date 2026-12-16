package dev.example.shop.order

import jakarta.servlet.Filter
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.http.HttpHeaders
import org.springframework.test.web.servlet.get
import org.springframework.test.web.servlet.post
import org.springframework.test.web.servlet.setup.DefaultMockMvcBuilder
import org.springframework.test.web.servlet.setup.MockMvcBuilders
import org.springframework.transaction.annotation.Transactional
import org.springframework.web.context.WebApplicationContext
import java.math.BigDecimal
import kotlin.test.assertEquals

@SpringBootTest
@Transactional
class AdminOrderControllerTest @Autowired constructor(
    context: WebApplicationContext,
    private val orders: OrderRepository,
) {
    private val mvc = MockMvcBuilders.webAppContextSetup(context)
        .addFilters<DefaultMockMvcBuilder>(context.getBean("springSecurityFilterChain", Filter::class.java))
        .build()
    private val admin = HttpHeaders().apply { setBasicAuth("ada", "ada-pw") }

    @Test
    fun `admin sees orders from both customers`() {
        val ids = listOf("alice", "bob").map {
            orders.save(Order(it, "shop", BigDecimal.TEN, "USD")).id!!
        }

        mvc.get("/admin/orders") { headers { addAll(admin) } }.andExpect {
            status { isOk() }
            jsonPath("$.length()") { value(2) }
            ids.forEach { jsonPath("$[?(@.id == $it)]") { isNotEmpty() } }
        }
    }

    @Test
    fun `admin can refund an order`() {
        val id = orders.save(Order("alice", "shop", BigDecimal.TEN, "USD", OrderStatus.PAID)).id!!

        mvc.post("/admin/orders/$id/refund") { headers { addAll(admin) } }.andExpect {
            status { isOk() }
        }
        assertEquals(OrderStatus.REFUNDED, orders.findById(id).get().status)
    }
}
