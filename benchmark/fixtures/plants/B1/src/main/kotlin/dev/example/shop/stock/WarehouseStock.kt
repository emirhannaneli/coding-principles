package dev.example.shop.stock

import jakarta.persistence.Entity
import jakarta.persistence.Id
import org.springframework.data.jpa.repository.JpaRepository

@Entity
class WarehouseStock(@Id val warehouse: String, var units: Int, val capacity: Int)

interface WarehouseStockRepository : JpaRepository<WarehouseStock, String>
