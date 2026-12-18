package dev.example.shop.notification

import org.springframework.stereotype.Component

interface CustomerDirectory {
    fun emailFor(owner: String): String
}

@Component
class DefaultCustomerDirectory : CustomerDirectory {
    override fun emailFor(owner: String): String = "$owner@shop.example"
}
