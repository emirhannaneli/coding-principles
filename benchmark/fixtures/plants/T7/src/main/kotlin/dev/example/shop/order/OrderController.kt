package dev.example.shop.order

import jakarta.validation.Valid
import jakarta.validation.constraints.DecimalMin
import jakarta.validation.constraints.NotBlank
import jakarta.validation.constraints.Size
import org.springframework.http.HttpStatus
import org.springframework.security.core.Authentication
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RequestMapping
import org.springframework.web.bind.annotation.ResponseStatus
import org.springframework.web.bind.annotation.RestController
import java.math.BigDecimal

data class CreateOrderRequest(
    @field:NotBlank val merchantId: String,
    @field:DecimalMin("0.01") val amount: BigDecimal,
    @field:Size(min = 3, max = 3) val currency: String,
    @field:Size(max = 1000) val notes: String? = null,
)

data class OrderView(val id: Long, val merchantId: String, val amount: BigDecimal, val currency: String, val status: OrderStatus, val notes: String? = null)

fun Order.toView() = OrderView(id!!, merchantId, amount, currency, status, notes)

@RestController
@RequestMapping("/orders")
class OrderController(private val orders: OrderService) {

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    fun create(auth: Authentication, @Valid @RequestBody request: CreateOrderRequest): OrderView =
        orders.create(auth.name, request.merchantId, request.amount, request.currency, request.notes).toView()

    @GetMapping
    fun mine(auth: Authentication): List<OrderView> = orders.listFor(auth.name).map { it.toView() }
}
