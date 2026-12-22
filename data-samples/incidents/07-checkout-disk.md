# Checkout host ran out of disk

Severity: high

Checkout stopped accepting orders at 03:12. The host's disk was 100% full: debug logging had been left on after Monday's investigation and wrote 40 GB in two days. With no space, the service couldn't write its session files and crashed on every request.

Actions: deleted the old debug logs, turned debug logging off, set up log rotation with a 5 GB cap, and added a disk usage alert at 80%.
