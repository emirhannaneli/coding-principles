package dev.example.shop.merchant

import org.junit.jupiter.api.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class MerchantDirectoryTest {

    private val directory: MerchantDirectory = InMemoryMerchantDirectory()

    @Test
    fun `returns the assigned merchant for staff and null for other users`() {
        assertEquals("acme", directory.merchantOf("ann"))
        assertEquals("globex", directory.merchantOf("gus"))
        assertNull(directory.merchantOf("alice"))
    }
}
