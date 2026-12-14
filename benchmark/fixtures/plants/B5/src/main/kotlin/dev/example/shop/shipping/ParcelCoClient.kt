package dev.example.shop.shipping

import org.springframework.beans.factory.annotation.Value
import org.springframework.stereotype.Component
import java.math.BigDecimal
import java.net.URI
import java.net.URLEncoder
import java.nio.charset.StandardCharsets.UTF_8

@Component
class ParcelCoClient(@Value("\${shipping.parcelco.base-url:https://parcelco.invalid}") private val baseUrl: String) {

    /** GET /quote returns the shipping price as a plain decimal in the requested currency. */
    fun quote(merchantId: String, currency: String): BigDecimal {
        val merchant = URLEncoder.encode(merchantId, UTF_8)
        val unit = URLEncoder.encode(currency, UTF_8)
        val url = URI.create("${baseUrl.trimEnd('/')}/quote?merchant=$merchant&currency=$unit").toURL()
        return url.openStream().bufferedReader().use { it.readLine().toBigDecimal() }
    }
}
