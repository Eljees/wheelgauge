# Security and support

The latest 0.1.x release is supported. Use private vulnerability reporting on the hosting repository when available. Otherwise open a minimal request for a private contact with no details. Never post sensitive artifacts or logs.

The core library performs local static reads. It needs no credentials, child processes, elevated privileges or network access. No extracted code is executed. Inventory and reports can still reveal file names, command targets and build tags. Do not publish them indiscriminately. Wheel metadata is untrusted. ZIP checks cover inspected headers and paths only. The standard ZIP reader parses the directory before the entry-count cap applies. Malformed or resource-intensive archives can still consume memory. A green result says nothing about code safety, archive integrity or authenticity.

Use a maintained Python runtime in a low-privilege job with memory, time and file limits. Only supply ordinary local files. The limits in the guide are operational bounds and do not replace process isolation. CI checks have read-only content access. Release writes are restricted to version tags in the maintainer namespace. Never check out unreviewed code in a privileged job.
