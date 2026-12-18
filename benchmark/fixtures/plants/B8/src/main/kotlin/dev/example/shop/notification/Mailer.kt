package dev.example.shop.notification

import org.slf4j.LoggerFactory
import org.springframework.stereotype.Component

interface Mailer {
    fun send(to: String, subject: String, body: String)
}

@Component
class LoggingMailer : Mailer {
    private val log = LoggerFactory.getLogger(LoggingMailer::class.java)

    override fun send(to: String, subject: String, body: String) {
        log.info("Sending email to {} with subject {}", to, subject)
    }
}
