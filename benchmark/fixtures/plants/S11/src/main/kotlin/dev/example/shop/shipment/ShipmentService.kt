package dev.example.shop.shipment

import org.springframework.stereotype.Service
import java.math.BigDecimal
import java.time.Instant

@Service
class ShipmentService {

    fun canCancel(shipment: Shipment): Boolean = when (shipment.status) {
        ShipmentStatus.CREATED, ShipmentStatus.PACKED -> true
        ShipmentStatus.SHIPPED, ShipmentStatus.DELIVERED, ShipmentStatus.CANCELLED -> false
    }

    fun cancel(shipment: Shipment) {
        check(canCancel(shipment)) { "Shipment for order ${shipment.orderId} is ${shipment.status} and cannot be cancelled" }
        shipment.status = ShipmentStatus.CANCELLED
    }

    fun advance(shipment: Shipment, now: Instant = Instant.now()) {
        when (shipment.status) {
            ShipmentStatus.CREATED -> shipment.status = ShipmentStatus.PACKED
            ShipmentStatus.PACKED -> shipment.status = ShipmentStatus.SHIPPED
            ShipmentStatus.SHIPPED -> {
                shipment.status = ShipmentStatus.DELIVERED
                shipment.deliveredAt = now
            }
            ShipmentStatus.DELIVERED, ShipmentStatus.CANCELLED ->
                throw IllegalStateException("Shipment for order ${shipment.orderId} is ${shipment.status} and cannot advance")
        }
    }

    /** Shipping fee still to be charged: nothing once the parcel is on its way or cancelled. */
    fun shippingFee(shipment: Shipment, base: BigDecimal): BigDecimal = when (shipment.status) {
        ShipmentStatus.CREATED, ShipmentStatus.PACKED -> base
        ShipmentStatus.SHIPPED, ShipmentStatus.DELIVERED, ShipmentStatus.CANCELLED -> BigDecimal.ZERO
    }

    fun notificationText(shipment: Shipment): String = when (shipment.status) {
        ShipmentStatus.CREATED -> "We received your order."
        ShipmentStatus.PACKED -> "Your order is packed."
        ShipmentStatus.SHIPPED -> "Your order is on its way."
        ShipmentStatus.DELIVERED -> "Your order was delivered."
        ShipmentStatus.CANCELLED -> "Your order was cancelled."
    }
}
