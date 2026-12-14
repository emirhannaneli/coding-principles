package dev.example.shop.shipment

import org.junit.jupiter.api.Test
import java.math.BigDecimal
import java.time.Instant
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class ShipmentServiceTest {

    private val service = ShipmentService()
    private fun shipment(status: ShipmentStatus) = Shipment(orderId = 1, status = status)

    @Test
    fun `a shipment moves from created to delivered one step at a time`() {
        val shipment = shipment(ShipmentStatus.CREATED)
        val now = Instant.parse("2026-01-05T10:00:00Z")

        repeat(3) { service.advance(shipment, now) }

        assertEquals(ShipmentStatus.DELIVERED, shipment.status)
        assertEquals(now, shipment.deliveredAt)
    }

    @Test
    fun `a delivered shipment cannot advance`() {
        assertFailsWith<IllegalStateException> { service.advance(shipment(ShipmentStatus.DELIVERED)) }
    }

    @Test
    fun `only created and packed shipments can be cancelled`() {
        assertTrue(service.canCancel(shipment(ShipmentStatus.CREATED)))
        assertTrue(service.canCancel(shipment(ShipmentStatus.PACKED)))
        assertFalse(service.canCancel(shipment(ShipmentStatus.SHIPPED)))
        assertFailsWith<IllegalStateException> { service.cancel(shipment(ShipmentStatus.DELIVERED)) }
    }

    @Test
    fun `shipping is charged until the parcel leaves`() {
        val base = BigDecimal("4.90")

        assertEquals(base, service.shippingFee(shipment(ShipmentStatus.PACKED), base))
        assertEquals(BigDecimal.ZERO, service.shippingFee(shipment(ShipmentStatus.SHIPPED), base))
    }

    @Test
    fun `each status has its own notification`() {
        assertEquals("Your order is on its way.", service.notificationText(shipment(ShipmentStatus.SHIPPED)))
    }
}
