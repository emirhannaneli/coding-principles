package dev.example.shop.order

import jakarta.persistence.ElementCollection
import jakarta.persistence.Embeddable
import jakarta.persistence.Entity
import jakarta.persistence.GeneratedValue
import jakarta.persistence.Id
import jakarta.persistence.Table
import java.math.BigDecimal

enum class OrderStatus { NEW, PAID }

@Embeddable
class OrderLine(val sku: String, val quantity: Int)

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
    @ElementCollection val lines: MutableList<OrderLine> = mutableListOf(),
)
