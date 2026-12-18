package dev.example.shop.stock

import org.springframework.http.HttpStatus
import org.springframework.stereotype.Component
import org.springframework.web.bind.annotation.ResponseStatus

@ResponseStatus(HttpStatus.CONFLICT)
class OutOfStockException(merchantId: String) : RuntimeException("Merchant $merchantId has no stock")

@Component
class Reservations {
    fun reserve(merchantId: String) {
        if (merchantId == "sold-out") throw OutOfStockException(merchantId)
    }
}
