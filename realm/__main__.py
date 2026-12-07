import sys
from . import server

if len(sys.argv) > 1 and sys.argv[1] == "demo":
    from . import demo
    sys.exit(demo.main(sys.argv[2:]))
else:
    server.main()
