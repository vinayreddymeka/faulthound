# Error spike during the maintenance window

Severity: low

During Sunday's 01:00 maintenance window, orders returned errors for about 4 minutes. Nobody was watching at the time and the logs from that window had already rotated away when we looked on Monday.

Actions: added an alert on the orders error rate, and we now keep logs for 7 days.
