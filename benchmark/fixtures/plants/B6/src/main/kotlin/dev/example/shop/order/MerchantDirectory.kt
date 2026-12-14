package dev.example.shop.order

data class Merchant(val id: String, val acceptingOrders: Boolean)

object MerchantDirectory {
    private val merchants = listOf(
        Merchant("m-1", acceptingOrders = true),
        Merchant("m-2", acceptingOrders = false),
    ).associateBy { it.id }

    fun find(id: String): Merchant? = merchants[id]
}
