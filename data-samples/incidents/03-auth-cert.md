# Auth down: internal certificate

Severity: high. Every login failed for 25 minutes.

Auth's internal TLS certificate expired at 00:00 UTC. Clients refused the handshake, so no one could sign in until the on-call engineer renewed it at 00:25.

Follow-ups: renewed the certificate, moved it to automatic renewal, and added an alert 14 days before expiry.
