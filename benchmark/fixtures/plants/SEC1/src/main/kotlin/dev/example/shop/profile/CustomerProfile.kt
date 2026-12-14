package dev.example.shop.profile

import jakarta.persistence.Entity
import jakarta.persistence.Id
import org.springframework.data.jpa.repository.JpaRepository
import java.math.BigDecimal

@Entity
class CustomerProfile(@Id val username: String, var displayName: String, var creditLimit: BigDecimal)

interface CustomerProfileRepository : JpaRepository<CustomerProfile, String>
