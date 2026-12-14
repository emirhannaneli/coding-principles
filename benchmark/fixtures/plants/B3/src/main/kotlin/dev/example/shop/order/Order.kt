package dev.example.shop.order

import jakarta.persistence.Entity
import jakarta.persistence.GeneratedValue
import jakarta.persistence.Id
import jakarta.persistence.Table
import java.math.BigDecimal
import java.time.Instant

enum class OrderStatus { NEW, PAID }

@Entity
@Table(name = "orders")
class Order(
    val owner: String,
    val merchantId: String,
    var amount: BigDecimal,
    val currency: String,
    var status: OrderStatus = OrderStatus.NEW,
    var paymentReference: String? = null,
    var discountCode: String? = null,
    @Id @GeneratedValue var id: Long? = null,
    var settledAt: Instant? = null,
)
