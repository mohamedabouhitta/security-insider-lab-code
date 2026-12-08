# Lab 4, Task 3: front-end interface

A small web page for the real-time cycle of Task 2. The user chooses an interface and a timespan and
starts a capture. The server then runs one cycle (capture -> flowmeter -> classifier -> XDP filter) and the
page shows every flow with source, destination, timestamp and result (Normal or Malicious).

| File | Purpose |
|---|---|
| `index.html` | the page (plain HTML, CSS and JavaScript, no libraries) |
| `ui_server.py` | the server (Python standard library): `GET /api/interfaces`, `POST /api/capture`; it uses the code of Task 2 |
| `run_ui.sh` | creates the test network with normal traffic (as in Task 2) and starts the server |

```bash
docker build -t xdp-lab4 ../task1       # once, see Task 1
docker build -t rt-lab ../task2         # once, see Task 2
docker run --rm --privileged -p 8080:8080 -v "$PWD/..":/lab4 rt-lab bash /lab4/task3/run_ui.sh
```

Then open http://localhost:8080, keep the interface `veth-srv`, enter a timespan (1 to 60 seconds, e.g. 10) and press
"Start packet capture". Stop the server with Ctrl-C.

The input is checked on the server: the interface must be one of the interfaces of the container, the timespan must be
between 1 and 60 seconds, and only one capture runs at a time.
