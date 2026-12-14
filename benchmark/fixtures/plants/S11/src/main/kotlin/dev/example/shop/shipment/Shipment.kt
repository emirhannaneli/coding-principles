package dev.example.shop.shipment

import java.time.Instant

enum class ShipmentStatus { CREATED, PACKED, SHIPPED, DELIVERED, CANCELLED }

class Shipment(
    val orderId: Long,
    var status: ShipmentStatus = ShipmentStatus.CREATED,
    var deliveredAt: Instant? = null,
)
