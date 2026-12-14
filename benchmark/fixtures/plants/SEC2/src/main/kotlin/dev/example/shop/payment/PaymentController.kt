package dev.example.shop.payment

import dev.example.shop.order.OrderView
import dev.example.shop.order.toView
import org.springframework.security.core.Authentication
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RestController

data class PaymentRequest(val orderId: Long, val cardToken: String)

@RestController
class PaymentController(private val payments: PaymentService) {

    @PostMapping("/payments")
    fun pay(auth: Authentication, @RequestBody request: PaymentRequest): OrderView =
        payments.payWithCard(request.orderId, auth.name, request.cardToken).toView()
}
