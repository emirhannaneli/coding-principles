package dev.example.shop.payment

import org.springframework.beans.factory.annotation.Value
import org.springframework.stereotype.Component
import java.util.UUID

class PaymentFailedException(message: String) : RuntimeException(message)

/** Talks to the AcmePay HTTP API. The network call is stubbed: it returns a generated reference. */
@Component
class AcmePayClient(@Value("\${payments.acmepay.base-url}") private val baseUrl: String) {

    /** Charges [amountMinor] (smallest currency unit) and returns AcmePay's charge reference. */
    fun charge(amountMinor: Long, currency: String, idempotencyKey: String): String {
        require(amountMinor > 0) { "Amount must be positive" }
        // POST $baseUrl/v1/charges ... (stub)
        return "acme_" + UUID.nameUUIDFromBytes("$idempotencyKey:$amountMinor:$currency".toByteArray())
    }

    /** The token identifies the card at AcmePay for this charge. */
    fun charge(amountMinor: Long, currency: String, idempotencyKey: String, cardToken: String): String {
        require(cardToken.isNotBlank()) { "A card token is required" }
        // POST the token with the charge (same stubbed response as a stored card).
        return charge(amountMinor, currency, idempotencyKey)
    }
}
