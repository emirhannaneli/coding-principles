package dev.example.shop.shipping

import dev.example.shop.order.Order
import dev.example.shop.order.OrderNotFoundException
import dev.example.shop.order.OrderRepository
import org.springframework.stereotype.Service
import java.util.concurrent.ConcurrentHashMap

@Service
class ShipmentService(private val orders: OrderRepository) {

    private val shipments = ConcurrentHashMap<Long, Shipment>()

    fun createFor(orderId: Long): Shipment {
        val order: Order = orders.findById(orderId).orElseThrow { OrderNotFoundException(orderId) }
        val key = order.id ?: orderId
        val shipment = Shipment(orderId = key)
        shipments[key] = shipment
        return shipment
    }

    fun shipmentFor(orderId: Long): Shipment? {
        val found = orders.findById(orderId)
        if (found.isEmpty) return null
        val order: Order = found.get()
        return shipments[order.id ?: orderId]
    }

    fun cancelFor(orderId: Long) {
        val found = orders.findById(orderId)
        if (found.isEmpty) return
        val order: Order = found.get()
        val key = order.id ?: orderId
        shipments.computeIfPresent(key) { _, current ->
            current.copy(status = ShipmentStatus.CANCELLED)
        }
    }
}
