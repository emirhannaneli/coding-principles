package dev.example.shop.security

import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.security.config.Customizer
import org.springframework.security.config.annotation.web.builders.HttpSecurity
import org.springframework.security.core.userdetails.User
import org.springframework.security.core.userdetails.UserDetailsService
import org.springframework.security.crypto.factory.PasswordEncoderFactories
import org.springframework.security.crypto.password.PasswordEncoder
import org.springframework.security.provisioning.InMemoryUserDetailsManager
import org.springframework.security.web.SecurityFilterChain

@Configuration
class SecurityConfig {

    @Bean
    fun filterChain(http: HttpSecurity): SecurityFilterChain =
        http
            .csrf { it.disable() }
            .authorizeHttpRequests {
                it.requestMatchers("/admin/**").hasRole("ADMIN")
                it.anyRequest().authenticated()
            }
            .httpBasic(Customizer.withDefaults())
            .build()

    @Bean
    fun passwordEncoder(): PasswordEncoder = PasswordEncoderFactories.createDelegatingPasswordEncoder()

    @Bean
    fun users(encoder: PasswordEncoder): UserDetailsService = InMemoryUserDetailsManager(
        User.withUsername("alice").password(encoder.encode("alice-pw")).roles("USER").build(),
        User.withUsername("bob").password(encoder.encode("bob-pw")).roles("USER").build(),
        User.withUsername("sam").password(encoder.encode("sam-pw")).roles("SUPPORT").build(),
        User.withUsername("ada").password(encoder.encode("ada-pw")).roles("ADMIN").build(),
    )
}
