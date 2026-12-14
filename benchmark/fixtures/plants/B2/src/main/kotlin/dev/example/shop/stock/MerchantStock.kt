package dev.example.shop.stock

import jakarta.persistence.Entity
import jakarta.persistence.Id
import org.springframework.data.jpa.repository.JpaRepository

@Entity
class MerchantStock(@Id val merchantId: String, var units: Int)

interface MerchantStockRepository : JpaRepository<MerchantStock, String>
