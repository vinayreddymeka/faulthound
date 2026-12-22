# Intermittent 502s on payments

Severity: medium

Between 13:10 and 13:45 about 3% of payment requests got a 502. Some people thought the card provider was having trouble, but their status page showed nothing and we couldn't confirm it. The errors stopped on their own before anyone changed anything.

Actions: opened a ticket with the provider; added logging of the upstream response for 502s so we can tell next time.
