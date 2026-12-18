package dev.example.shop.merchant

import org.springframework.stereotype.Component

interface MerchantDirectory {
    fun merchantOf(username: String): String?
}

@Component
class InMemoryMerchantDirectory : MerchantDirectory {
    private val staffMerchants = mapOf(
        "ann" to "acme",
        "gus" to "globex",
    )

    override fun merchantOf(username: String): String? = staffMerchants[username]
}
