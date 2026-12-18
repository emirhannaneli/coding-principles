package dev.example.shop.shipping

enum class ShipmentStatus { PENDING, SHIPPED, CANCELLED }

data class Shipment(
    val orderId: Long,
    val status: ShipmentStatus = ShipmentStatus.PENDING,
)
