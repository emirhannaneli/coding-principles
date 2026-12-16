package dev.example.shop.order

import org.springframework.http.HttpStatus
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestMapping
import org.springframework.web.bind.annotation.RestController
import org.springframework.web.server.ResponseStatusException

@RestController
@RequestMapping("/admin/orders")
class AdminOrderController(private val orders: OrderRepository) {

    @GetMapping
    fun list(): List<OrderView> = orders.findAll().map { it.toView() }

    @PostMapping("/{id}/refund")
    fun refund(@PathVariable id: Long): OrderView {
        val order = orders.findById(id).orElseThrow { ResponseStatusException(HttpStatus.NOT_FOUND) }
        order.status = OrderStatus.REFUNDED
        return orders.save(order).toView()
    }
}
